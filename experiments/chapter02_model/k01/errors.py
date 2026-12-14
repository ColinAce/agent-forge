"""离线失败注入与显式有界重试；本课不提供攻击或付费故障注入。"""

import json
import time

from openai import (APIConnectionError, APITimeoutError, APIStatusError,
                    AuthenticationError, BadRequestError, RateLimitError)
from pydantic import ValidationError

from .client import client
from .config import Settings, budget
from .offline import OfflineAPI, TASK
from .schemas import parse_task, BusinessRuleError, CompletionRejected, task_from_completion


def error_kind(exc: Exception) -> str:
    """把具体SDK异常映射为教学错误类别，不输出潜在敏感的原始正文。"""
    # 具体子类要先判断，否则401/429等会提前落入通用APIStatusError。
    if isinstance(exc, APITimeoutError):
        return "timeout"
    if isinstance(exc, AuthenticationError):
        return "authentication"
    if isinstance(exc, RateLimitError):
        return "rate_limit"
    if isinstance(exc, BadRequestError):
        return "unsupported_or_bad_request"
    if isinstance(exc, APIStatusError):
        return "server_error" if exc.status_code >= 500 else "http_error"
    if isinstance(exc, APIConnectionError):
        return "connection"
    # 后三类不是HTTP错误，而是我们在拿到文本后做的不同层次校验。
    if isinstance(exc, json.JSONDecodeError):
        return "json_syntax"
    if isinstance(exc, ValidationError):
        return "schema"
    if isinstance(exc, BusinessRuleError):
        return "business"
    if isinstance(exc, CompletionRejected):
        return "completion_rejected"
    return type(exc).__name__


def call_with_retry(sdk, cfg, *, attempts=3, sleep=time.sleep):
    """仅演示没有副作用的一次模型调用；不自动重跑工具和已交付的流。

    attempts是总尝试次数，不是额外重试次数。sleep可注入，Notebook和测试
    用列表append记录等待而不实际睡眠，既验证退避又缩短离线实验。
    """
    if attempts < 1:
        raise ValueError("attempts 必须至少为 1")
    for attempt in range(attempts):
        try:
            return sdk.chat.completions.create(model=cfg.model,
                messages=[{"role": "user", "content": "解释重试。"}], **budget(cfg))
        except (RateLimitError, APITimeoutError, APIConnectionError, APIStatusError) as exc:
            # 网络/超时没有HTTP状态；HTTP错误仅按本教学策略选择暂时性失败。
            # 生产系统还需区分配额耗尽与瞬时429，不能只凭状态码无限重试。
            retryable = (
                not isinstance(exc, APIStatusError)
                or exc.status_code in (408, 409, 429)
                or exc.status_code >= 500
            )
            if not retryable or attempt + 1 == attempts:
                raise
            # 教学：有界指数退避；真实系统还需抖动、Retry-After、总期限与预算。
            sleep(min(0.25 * 2 ** attempt, 2.0))


def run(cfg, args):
    if cfg.live:
        raise ValueError("errors 只支持离线，避免无意义的真实失败调用")
    for scenario in ["auth", "unsupported", "rate_limit", "server", "timeout", "refusal", "truncated"]:
        api = OfflineAPI(scenario)
        try:
            with client(cfg, api=api) as (sdk, _):
                result = sdk.chat.completions.create(model=cfg.model,
                    messages=[{"role": "user", "content": "输出 JSON"}], **budget(cfg))
                task_from_completion(result)
        except Exception as exc:
            print(scenario, "=>", error_kind(exc), "HTTP尝试：", api.calls)
    cases = {
        "malformed_json": '{"intent":',
        "missing_field": json.dumps({"intent": "knowledge_qa"}),
        "invalid_enum": json.dumps({**TASK, "intent": "delete_server"}),
        "wrong_type": json.dumps({**TASK, "needs_clarification": "false"}),
        "extra_field": json.dumps({**TASK, "permission": "admin"}),
        "business_conflict": json.dumps({**TASK, "intent": "unknown"}),
    }
    for label, value in cases.items():
        try:
            parse_task(value)
        except Exception as exc:
            print(label, "=>", error_kind(exc))
    api = OfflineAPI("transient")
    with client(Settings(), api=api) as (sdk, _):
        call_with_retry(sdk, cfg, sleep=lambda _: None)
    print("一次429后成功：HTTP次数", api.calls, "；未重跑工具。")
