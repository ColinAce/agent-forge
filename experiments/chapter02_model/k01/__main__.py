"""在仓库根运行 python -m experiments.chapter02_model.k01 --help。"""

import argparse
import sys

from .config import settings, ConfigurationError
from .errors import error_kind


def parser():
    p = argparse.ArgumentParser(description="K01 模型交互学习；默认完全离线，--live 才发真实请求")
    p.add_argument("lesson", choices=["basic", "messages", "stream", "structured", "tools", "errors", "async", "compare", "responses"])
    p.add_argument("--live", action="store_true", help="显式启用真实模型，可能产生费用")
    p.add_argument("--provider", choices=["deepseek", "openai"], default="deepseek")
    p.add_argument("--model", help="真实服务支持的确切模型 ID，不根据名字猜测能力")
    p.add_argument("--mode", choices=["prompt", "json", "schema", "tool", "langchain"], default="schema")
    p.add_argument("--all-modes", action="store_true", help="compare 时跑五种方式；真实模式会发多次请求")
    p.add_argument("--timeout", type=float, default=30)
    p.add_argument("--output-tokens", type=int, default=512)
    p.add_argument("--token-field", choices=["max_tokens", "max_completion_tokens"], default="max_tokens")
    p.add_argument("--temperature", type=float, help="basic 可选；未指定就不发，部分模型不支持")
    p.add_argument("--no-stream-usage", action="store_true", help="端点不支持 include_usage 时显式关闭")
    return p


def main():
    args = parser().parse_args()
    if args.timeout <= 0 or args.output_tokens <= 0:
        parser().error("timeout 和 output-tokens 必须为正数")
    if args.live and args.lesson == "errors":
        parser().error("errors 仅离线，不发送真实故障请求")
    from . import basic, streaming, structured, tools, errors, async_calls, compare
    lessons = {"basic": basic.run, "messages": basic.conversation, "stream": streaming.run,
               "structured": structured.run, "errors": errors.run, "async": async_calls.run,
               "compare": compare.run, "responses": basic.responses, "tools": tools.run}
    try:
        cfg = settings(args)
        print("运行位置：本地进程；模式：", "真实模型请求" if cfg.live else "离线模拟，不读取真实密钥/不联网")
        lessons[args.lesson](cfg, args)
        return 0
    except KeyboardInterrupt:
        print("调用已在客户端中断；不能据此保证服务端已停止或不计费。", file=sys.stderr)
        return 130
    except Exception as exc:
        # 不打印供应商错误正文/请求头，避免凭证或用户内容意外进入日志。
        print(f"失败类型：{error_kind(exc)}；status={getattr(exc, 'status_code', None)}", file=sys.stderr)
        if isinstance(exc, ConfigurationError) or (isinstance(exc, ValueError) and not args.live):
            print(str(exc), file=sys.stderr)
        print("检查模型能力、配置和学习说明；不会静默换模型或自动部署。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
