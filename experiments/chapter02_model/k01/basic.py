"""01：原生请求、参数与返回；02：无状态消息与多轮。"""

import json
import time

from .client import client, metadata
from .config import budget
from .schemas import checked_message


def run(cfg, args):
    messages = [{"role": "system", "content": "用中文简洁回答，未知内容不要编造。"},
                {"role": "user", "content": "解释线程与进程的一个区别。"}]
    kwargs = {"model": cfg.model, "messages": messages, **budget(cfg)}
    if args.temperature is not None:
        kwargs["temperature"] = args.temperature
    # 展示字段和消息元数据；真实用户正文和凭证不进入自动日志。
    print("请求字段：", sorted(kwargs))
    print("消息角色：", [m["role"] for m in messages])
    with client(cfg) as (sdk, _):
        started = time.perf_counter()
        result = sdk.chat.completions.create(**kwargs)
        print("回答：", checked_message(result).content)
        print(json.dumps(metadata(result, started), ensure_ascii=False, indent=2))


def conversation(cfg, args):
    history = [{"role": "system", "content": "你是技术学习助手，不编造用户的经历。"},
               {"role": "user", "content": "我正在学习 Java 线程池。"}]
    with client(cfg) as (sdk, offline):
        first = sdk.chat.completions.create(model=cfg.model, messages=history, **budget(cfg))
        first_msg = checked_message(first)
        history.append({"role": "assistant", "content": first_msg.content or ""})
        history.append({"role": "user", "content": "刚才我在学什么？"})
        # 对照省略历史和携带历史；每次都显式构造请求。
        for label, messages in [("省略历史", [history[0], history[-1]]), ("携带历史", history)]:
            result = sdk.chat.completions.create(model=cfg.model, messages=messages, **budget(cfg))
            print(label, "消息数：", len(messages), "回答：", checked_message(result).content)
        if offline:
            print("离线只验证第二次/第三次确实发送了不同消息集合，不证明模型记忆质量。")
            print("HTTP 请求的消息数：", [len(r["messages"]) for r in offline.requests])


def responses(cfg, args):
    # 只有明确支持 Responses 的端点才可 --live；兼容 Chat 不等于兼容 Responses。
    with client(cfg) as (sdk, _):
        result = sdk.responses.create(model=cfg.model,
            instructions="简洁回答。", input="用一句话解释上下文窗口。",
            max_output_tokens=cfg.output_tokens)
        if result.status != "completed" or not result.output_text:
            raise ValueError(f"Responses 未完整返回文本：{result.status}")
        print(result.output_text)
        print("状态：", result.status, "usage：", result.usage)
