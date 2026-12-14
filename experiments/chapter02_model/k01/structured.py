"""同一任务的五条结构化路径；不把请求不支持偷偷变成另一模式。"""

import json
import time

from .client import client, metadata
from .config import budget
from .schemas import (TaskIntent, SYSTEM_TASK, USER_TASK, task_from_completion,
                      checked_message, parse_task, CompletionRejected, validate_business)


MODES = ("prompt", "json", "schema", "tool", "langchain")


def request_options(mode: str) -> dict:
    """同一Pydantic模型生成一份Schema，让不同策略比较的是同一任务契约。

    prompt不附加生成约束；json只要求JSON对象；schema约束返回结构；
    tool约束工具参数。Provider若不支持，保留失败而不是静默回退。
    """
    schema = TaskIntent.model_json_schema()
    if mode == "prompt":
        return {}
    if mode == "json":
        return {"response_format": {"type": "json_object"}}
    if mode == "schema":
        return {"response_format": {"type": "json_schema", "json_schema": {
            "name": "task_intent", "strict": True, "schema": schema}}}
    if mode == "tool":
        return {"tools": [{"type": "function", "function": {
            "name": "submit_intent", "description": "提交抽取结果，不执行实际操作",
            "strict": True, "parameters": schema}}],
            "tool_choice": {"type": "function", "function": {"name": "submit_intent"}}}
    raise ValueError(f"未知原生模式：{mode}")


def checked_tool(completion) -> TaskIntent:
    message = checked_message(completion)
    calls = message.tool_calls or []
    if completion.choices[0].finish_reason != "tool_calls" or len(calls) != 1:
        raise CompletionRejected("要求恰好一个工具提交结果")
    call = calls[0]
    if call.type != "function" or call.function.name != "submit_intent":
        raise CompletionRejected("工具类型或名字不在允许范围")
    # arguments 是 JSON 字符串，不是执行过的结果；这里是抽取，不运行工具。
    return parse_task(call.function.arguments)


def extract(cfg, *, mode="schema", prompt=USER_TASK, api=None):
    # Prompt与Schema在这里统一，避免每种路径自行改任务导致不公平对比。
    # Schema文本放进提示词便于prompt基线；严格模式仍依赖API实际支持。
    messages = [{"role": "system", "content": SYSTEM_TASK + "\nSchema: " +
                 json.dumps(TaskIntent.model_json_schema(), ensure_ascii=False)},
                {"role": "user", "content": prompt}]
    if mode == "langchain":
        return langchain_extract(cfg, messages, api=api)
    with client(cfg, api=api) as (sdk, _):
        started = time.perf_counter()
        result = sdk.chat.completions.create(model=cfg.model, messages=messages,
                    **budget(cfg), **request_options(mode))
        # 工具路径解析arguments；其他原生路径解析content，不能混拿字段。
        task = checked_tool(result) if mode == "tool" else task_from_completion(result)
        return task, metadata(result, started)


def langchain_extract(cfg, messages, *, api=None):
    # 使用同样的端点、模型、业务 Schema 和离线 HTTP 替身；方便观察框架封装。
    import httpx
    from langchain_openai import ChatOpenAI
    from .offline import OfflineAPI
    transport = None if cfg.live else httpx.MockTransport(api or OfflineAPI())
    with httpx.Client(transport=transport, timeout=cfg.timeout) as http:
        llm = ChatOpenAI(model=cfg.model, api_key=cfg.api_key, base_url=cfg.base_url,
                        http_client=http, timeout=cfg.timeout, max_retries=0,
                        **budget(cfg))
        wrapped = llm.with_structured_output(TaskIntent, method="json_schema",
                                              strict=True, include_raw=True)
        started = time.perf_counter()
        result = wrapped.invoke(messages)
        if result["parsing_error"] is not None or result["parsed"] is None:
            raise CompletionRejected("LangChain 未得到可解析结构；检查原始响应和错误类型")
        raw = result["raw"]
        response = raw.response_metadata
        if response.get("finish_reason") != "stop" or raw.additional_kwargs.get("refusal"):
            raise CompletionRejected("LangChain 响应拒绝或未正常结束")
        task = validate_business(TaskIntent.model_validate(result["parsed"], strict=True))
        return task, {"elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
                      "usage": raw.usage_metadata, "framework": "langchain",
                      "finish_reason": response.get("finish_reason")}


def run(cfg, args):
    task, stats = extract(cfg, mode=args.mode)
    print(task.model_dump_json(indent=2))
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("结构与业务校验通过，仍需对照原文判断实体/约束是否正确；本示例不执行任何业务工具。")
