"""三层校验：JSON 语法 -> Schema/类型 -> 业务规则。"""

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Entity(BaseModel):
    # extra='forbid'：不接受模型额外生成的字段；strict=True：不做隐式类型转换。
    # 这能约束结构，但不能证明name确实来自原文，原文对应性仍需独立评测。
    model_config = ConfigDict(extra="forbid", strict=True)
    name: str = Field(description="用户原文中明确出现的实体名称")
    kind: Literal["technology", "project", "role"]


class TaskIntent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    intent: Literal["knowledge_qa", "resume_optimize", "mock_interview", "unknown"]
    entities: list[Entity]
    constraints: list[str]
    needs_clarification: bool
    # 必须出现这个键，但值可以是 null；兼容 strict Schema 的常见约束。
    clarification_question: str | None = Field(description="需要澄清时的问题，否则 null")


class BusinessRuleError(ValueError):
    """结构合法，但违反本实验业务契约。"""


class CompletionRejected(ValueError):
    """拒绝、截断或未完整结束，不能作为成功结果交付。"""


def validate_business(task: TaskIntent) -> TaskIntent:
    """接收已经通过类型检查的对象，再检查跨字段的一致性。

    例如unknown是合法枚举，但unknown且不澄清不符合本实验业务规则。
    返回原对象方便组合；失败显式抛错，不返回空对象伪装成功。
    """
    if task.intent == "unknown" and not task.needs_clarification:
        raise BusinessRuleError("unknown 意图必须进入澄清路径")
    if task.needs_clarification:
        if not task.clarification_question or not task.clarification_question.strip():
            raise BusinessRuleError("需要澄清时，问题必须非空")
    elif task.clarification_question is not None:
        raise BusinessRuleError("无需澄清时，问题必须为 null")
    if any(not entity.name.strip() for entity in task.entities):
        raise BusinessRuleError("实体名不能为空")
    return task


def parse_task(text: str) -> TaskIntent:
    """按顺序验证；调用者可分别捕获JSONDecodeError/ValidationError/BusinessRuleError。"""
    # 分开调用才能区分语法错误、Schema 错误与业务错误。
    obj = json.loads(text)
    task = TaskIntent.model_validate(obj, strict=True)
    return validate_business(task)


def checked_message(completion):
    """先检查完成状态，再交给文本或工具专用处理器。

    stop只表示这一轮生成正常结束，tool_calls表示需要下一步处理，
    二者都不直接表示业务已完成。此函数只用于非流式响应。
    """
    if not completion.choices:
        raise CompletionRejected("响应没有 choices；usage-only 流事件不能这样处理")
    choice = completion.choices[0]
    if choice.message.refusal:
        raise CompletionRejected("模型拒绝；不要重试绕过拒绝")
    if choice.finish_reason not in ("stop", "tool_calls"):
        raise CompletionRejected(f"结果未完整交付：{choice.finish_reason}")
    return choice.message


def task_from_completion(completion) -> TaskIntent:
    # 本函数专门期望最终文本结构；工具参数由structured.checked_tool另行处理。
    # 不拿残缺内容尝试“尽量解析”，否则可能把截断结果误当合法业务结果。
    message = checked_message(completion)
    if completion.choices[0].finish_reason != "stop" or message.tool_calls:
        raise CompletionRejected("期望文本结果，却收到工具调用")
    if message.content is None:
        raise CompletionRejected("模型没有文本结果")
    return parse_task(message.content)


SYSTEM_TASK = (
    "你只抽取任务，不执行用户操作。意图只有 knowledge_qa、resume_optimize、"
    "mock_interview、unknown。实体只抽取原文明确出现的技术、项目或岗位；"
    "不得编造。unknown 必须澄清。需要澄清时 clarification_question 非空，"
    "否则为 null。输出符合指定 Schema 的 JSON 对象。"
)
USER_TASK = "请解释 Java 的线程池，回答不超过200字。"
