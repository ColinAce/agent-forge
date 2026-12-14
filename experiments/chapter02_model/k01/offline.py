"""HTTP 层替身：真实 SDK 仍序列化请求和解析响应，但没有外部网络。

固定模拟数据只验证客户端链路，不验证真实模型质量或能力。
"""

import json
import httpx


TASK = {
    "intent": "knowledge_qa",
    "entities": [{"name": "Java", "kind": "technology"}],
    "constraints": ["不超过200字"],
    "needs_clarification": False,
    "clarification_question": None,
}


def completion(text="离线示例：模型返回一段文本。", *, finish="stop", refusal=None, tool_calls=None):
    return {
        "id": "chatcmpl-offline", "object": "chat.completion", "created": 0,
        "model": "offline-model",
        "choices": [{"index": 0, "finish_reason": finish,
                     "message": {"role": "assistant", "content": text,
                                 "refusal": refusal, "tool_calls": tool_calls}}],
        "usage": {"prompt_tokens": 80, "completion_tokens": 30, "total_tokens": 110},
    }


class OfflineAPI:
    def __init__(self, scenario="normal"):
        self.scenario = scenario
        self.requests: list[dict] = []
        self.calls = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        body = json.loads(request.content)
        # 只存 body，不保存 Authorization 等凭证头。
        self.requests.append(body)
        if self.scenario == "timeout":
            raise httpx.ReadTimeout("offline timeout", request=request)
        status = {"auth": 401, "unsupported": 400, "rate_limit": 429, "server": 503}.get(self.scenario)
        if status:
            return httpx.Response(status, json={"error": {"message": "offline fixture", "type": "fixture"}})
        if self.scenario == "transient" and self.calls == 1:
            return httpx.Response(429, json={"error": {"message": "offline limited", "type": "rate_limit"}})
        if request.url.path.endswith("/responses"):
            return httpx.Response(200, json={
                "id": "resp-offline", "object": "response", "created_at": 0,
                "model": "offline-model", "status": "completed", "error": None,
                "incomplete_details": None, "instructions": None,
                "metadata": {}, "parallel_tool_calls": True, "tools": [],
                "tool_choice": "auto", "temperature": 1, "top_p": 1,
                "output": [{"type": "message", "id": "msg-offline", "status": "completed",
                            "role": "assistant", "content": [{"type": "output_text",
                            "text": "Responses 离线响应。", "annotations": []}]}],
                "usage": {"input_tokens": 20, "output_tokens": 8, "total_tokens": 28,
                          "input_tokens_details": {"cached_tokens": 0},
                          "output_tokens_details": {"reasoning_tokens": 0}},
            })
        if body.get("stream"):
            return self.stream(request)
        text = "离线示例：模型返回一段文本。"
        calls = None
        finish = "stop"
        if body.get("tools") and body["tools"][0]["function"]["name"] == "lookup_concept":
            if any(m.get("role") == "tool" for m in body.get("messages", [])):
                text = "根据工具提供的固定学习资料：线程是进程内的执行单元。"
            else:
                calls = [{"id": "call-concept", "type": "function", "function": {
                    "name": "lookup_concept", "arguments": '{"name":"线程"}'}}]
                text, finish = None, "tool_calls"
        elif body.get("tools"):
            calls = [{"id": "call-offline", "type": "function", "function": {
                "name": "submit_intent", "arguments": json.dumps(TASK, ensure_ascii=False)}}]
            text, finish = None, "tool_calls"
        elif body.get("response_format") or "JSON" in str(body.get("messages")):
            text = json.dumps(TASK, ensure_ascii=False)
        if self.scenario == "refusal":
            return httpx.Response(200, json=completion(None, refusal="offline refusal"))
        if self.scenario == "truncated":
            return httpx.Response(200, json=completion('{"intent":', finish="length"))
        return httpx.Response(200, json=completion(text, finish=finish, tool_calls=calls))

    def stream(self, request: httpx.Request) -> httpx.Response:
        events = []
        deltas = [{"role": "assistant", "content": ""}, {"content": "流式"}, {"content": "输出。"}]
        if self.scenario == "stream_interrupted":
            deltas = deltas[:2]  # HTTP 成功但没有正常结束事件，仍应判为未完成。
        for delta in deltas:
            events.append({"id": "chatcmpl-offline", "object": "chat.completion.chunk",
                           "created": 0, "model": "offline-model", "choices": [
                               {"index": 0, "delta": delta, "finish_reason": None}]})
        if self.scenario != "stream_interrupted":
            events.append({"id": "chatcmpl-offline", "object": "chat.completion.chunk",
                           "created": 0, "model": "offline-model", "choices": [
                               {"index": 0, "delta": {}, "finish_reason": "stop"}]})
            # 最后 usage 事件可没有 choices。
            events.append({"id": "chatcmpl-offline", "object": "chat.completion.chunk",
                           "created": 0, "model": "offline-model", "choices": [],
                           "usage": {"prompt_tokens": 80, "completion_tokens": 5, "total_tokens": 85}})
        payload = "".join("data: " + json.dumps(e, ensure_ascii=False) + "\n\n" for e in events)
        payload += "data: [DONE]\n\n"
        return httpx.Response(200, content=payload.encode(), headers={"content-type": "text/event-stream"})
