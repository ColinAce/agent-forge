"""有界并发示例：异步不等于无限配额，局部失败不丢失其他结果。"""

import asyncio

from .client import async_client
from .config import budget
from .errors import error_kind
from .schemas import checked_message


async def batch(cfg, prompts, *, concurrency=2):
    if concurrency < 1:
        raise ValueError("concurrency 必须为正数")
    sem = asyncio.Semaphore(concurrency)
    async with async_client(cfg) as sdk:
        async def one(index, prompt):
            async with sem:
                try:
                    result = await sdk.chat.completions.create(model=cfg.model,
                        messages=[{"role": "user", "content": prompt}], **budget(cfg))
                    return {"index": index, "ok": True, "text": checked_message(result).content}
                except Exception as exc:
                    return {"index": index, "ok": False, "error": error_kind(exc)}
        # 如果调用者取消 batch，不吞掉 CancelledError，客户端连接按上下文关闭。
        return await asyncio.gather(*(one(i, p) for i, p in enumerate(prompts)))


def run(cfg, args):
    print(asyncio.run(batch(cfg, ["解释线程。", "解释进程。", "解释协程。"])))
    print("取消本地请求不保证服务端停止计算或不计费；离线瞬时响应不用于吞吐结论。")
