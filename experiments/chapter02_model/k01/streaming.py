"""流式不是每个事件都包含一个 token；未正常结束的输出不能算完整成功。"""

import time

from .client import client
from .config import budget
from .schemas import CompletionRejected


def collect(stream, *, emit=False, started=None):
    started = time.perf_counter() if started is None else started
    ttft = None
    parts = []
    finish = None
    usage = None
    for chunk in stream:
        if chunk.usage:
            usage = chunk.usage.model_dump()
        for choice in chunk.choices:
            if getattr(choice.delta, "refusal", None):
                raise CompletionRejected("流式响应拒绝")
            text = choice.delta.content
            if text:
                if ttft is None:
                    ttft = (time.perf_counter() - started) * 1000
                parts.append(text)
                if emit:
                    print(text, end="", flush=True)
            if choice.finish_reason is not None:
                finish = choice.finish_reason
    if finish != "stop":
        raise CompletionRejected(f"流式未正常完成：{finish}；已显示部分文本不能当完整答案")
    return {"text": "".join(parts), "finish_reason": finish, "usage": usage,
            "ttft_ms": round(ttft, 2) if ttft is not None else None,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}


def run(cfg, args):
    with client(cfg) as (sdk, _):
        # include_usage 是可选能力；不支持时显式关闭，不静默假造 usage。
        kwargs = {} if args.no_stream_usage else {"stream_options": {"include_usage": True}}
        started = time.perf_counter()
        with sdk.chat.completions.create(model=cfg.model,
                messages=[{"role": "user", "content": "解释什么是流式输出。"}],
                stream=True, **budget(cfg), **kwargs) as stream:
            result = collect(stream, emit=True, started=started)
        print("\n统计（客户端 TTFT，从调用前到首个非空内容片段，含网络/排队）：")
        print({k: v for k, v in result.items() if k != "text"})
