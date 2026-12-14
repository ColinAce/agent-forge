"""配置与客户端集中管理；日志只输出安全元数据，不自动输出用户原文。"""

from contextlib import contextmanager, asynccontextmanager
import time

import httpx
from openai import OpenAI, AsyncOpenAI

from .config import Settings
from .offline import OfflineAPI


@contextmanager
def client(cfg: Settings, *, api=None):
    """生成一个有明确生命周期的同步SDK客户端。

    离线时transport拦截所有HTTP；live时由HTTPX实际联网。
    with结束关闭SDK/连接池，避免Notebook反复运行后遗留连接。
    api参数允许测试注入指定失败，不改变真实模型配置。
    """
    api = api or OfflineAPI()
    transport = None if cfg.live else httpx.MockTransport(api)
    with httpx.Client(transport=transport, timeout=cfg.timeout) as http:
        # 禁用 SDK 内部自动重试，教学时保持一次应用尝试=一次 HTTP 请求。
        with OpenAI(api_key=cfg.api_key, base_url=cfg.base_url, http_client=http,
                    timeout=cfg.timeout, max_retries=0) as sdk:
            yield sdk, (None if cfg.live else api)


@asynccontextmanager
async def async_client(cfg: Settings):
    # 异步客户端在await等待网络时释放执行机会；本身不限制任务并发数。
    # 信号量和任务取消的管理在Notebook08/async_calls.py中实现。
    api = OfflineAPI()
    transport = None if cfg.live else httpx.MockTransport(api)
    async with httpx.AsyncClient(transport=transport, timeout=cfg.timeout) as http:
        async with AsyncOpenAI(api_key=cfg.api_key, base_url=cfg.base_url,
                               http_client=http, timeout=cfg.timeout, max_retries=0) as sdk:
            yield sdk


def metadata(result, started: float) -> dict:
    # 只记录安全诊断元数据。调用方要另行判断是否脱敏/允许保存输入与答案。
    return {
        "request_id": getattr(result, "_request_id", None),
        "model": result.model,
        "finish_reason": result.choices[0].finish_reason if result.choices else None,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "usage": result.usage.model_dump() if result.usage else None,
    }
