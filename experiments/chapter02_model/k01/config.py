"""显式选择离线/真实调用，不在导入阶段创建客户端或发送请求。"""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[3]


class ConfigurationError(ValueError):
    """可安全展示给用户的配置提示，不包含真实配置值。"""


@dataclass(frozen=True)
class Settings:
    live: bool = False
    provider: str = "deepseek"
    model: str = "offline-model"
    api_key: str = "offline-placeholder"
    base_url: str = "https://offline.invalid/v1"
    timeout: float = 30.0
    token_field: str = "max_tokens"
    output_tokens: int = 512


def settings(args) -> Settings:
    if not args.live:
        return Settings(token_field=args.token_field, output_tokens=args.output_tokens)
    # 只在用户显式 --live 时读取 .env；不会覆盖当前进程已经指定的变量。
    load_dotenv(ROOT / ".env", override=False)
    prefix = "DEEPSEEK" if args.provider == "deepseek" else "OPENAI"
    key = os.getenv(f"{prefix}_API_KEY", "").strip()
    model = args.model or os.getenv(f"K01_{prefix}_MODEL", "").strip()
    if not key or not model:
        raise ConfigurationError(f"真实调用需要 {prefix}_API_KEY 和 --model（或 K01_{prefix}_MODEL）")
    base = os.getenv(f"{prefix}_BASE_URL")
    if prefix == "OPENAI":
        base = base or os.getenv("OPENAI_API_BASE")
    base = base or ("https://api.deepseek.com" if prefix == "DEEPSEEK" else "https://api.openai.com/v1")
    return Settings(True, args.provider, model, key, base, args.timeout,
                    args.token_field, args.output_tokens)


def budget(cfg: Settings) -> dict:
    # 根据实际接口选择字段，不同时发送两个，不静默删去不支持的参数。
    return {cfg.token_field: cfg.output_tokens}
