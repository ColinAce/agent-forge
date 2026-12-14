"""模型提出调用 -> 程序校验与执行 -> tool 结果回传 -> 模型回答。

这里只允许一个只读固定词条工具，限制两次模型调用；完整动态 Loop 留到 K02/K03。
"""

from typing import Literal
import json

from pydantic import BaseModel, ConfigDict

from .client import client
from .config import budget
from .schemas import checked_message, CompletionRejected


class ConceptArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: Literal["线程", "进程"]


CONCEPTS = {"线程": "线程是进程内的执行单元，同进程线程共享部分资源。",
            "进程": "进程是程序运行的实例，通常有独立地址空间。"}


def lookup_concept(arguments: str) -> str:
    # json.loads 不使用 eval；枚举白名单，无 shell、文件或外部写入。
    params = ConceptArgs.model_validate(json.loads(arguments), strict=True)
    return json.dumps({"concept": params.name, "definition": CONCEPTS[params.name],
                       "source": "K01 固定教学词条"}, ensure_ascii=False)


def roundtrip(cfg, *, api=None):
    messages = [{"role": "system", "content": "依据查询工具解释概念，工具没有提供的信息不要编造。"},
                {"role": "user", "content": "查询词条，解释什么是线程。"}]
    tools = [{"type": "function", "function": {"name": "lookup_concept",
              "description": "查询固定教学词条，仅支持线程/进程，无外部操作",
              "strict": True, "parameters": ConceptArgs.model_json_schema()}}]
    with client(cfg, api=api) as (sdk, _):
        first = sdk.chat.completions.create(model=cfg.model, messages=messages,
             tools=tools, tool_choice={"type": "function", "function": {"name": "lookup_concept"}},
             **budget(cfg))
        message = checked_message(first)
        if first.choices[0].finish_reason != "tool_calls" or len(message.tool_calls or []) != 1:
            raise CompletionRejected("教学要求恰好一个工具调用")
        call = message.tool_calls[0]
        if call.type != "function" or call.function.name != "lookup_concept":
            raise CompletionRejected("不允许的工具名称/类型")
        result = lookup_concept(call.function.arguments)
        messages.append(message.model_dump(exclude_none=True))
        messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        second = sdk.chat.completions.create(model=cfg.model, messages=messages,
                         tools=tools, tool_choice="none", **budget(cfg))
        final = checked_message(second)
        if final.tool_calls or second.choices[0].finish_reason != "stop":
            raise CompletionRejected("第二次调用必须停止并给出文本")
        return {"tool_name": call.function.name, "tool_call_id": call.id,
                "tool_result": json.loads(result), "answer": final.content}


def run(cfg, args):
    print(json.dumps(roundtrip(cfg), ensure_ascii=False, indent=2))
    print("模型不会自己执行 Python；程序按白名单校验并执行只读词条工具。")
