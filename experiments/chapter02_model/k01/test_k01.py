"""离线测试：真实 SDK + HTTP Mock，不连接模型服务或读取真实凭证。"""

import asyncio
import json
import unittest
from unittest.mock import patch

from openai import AuthenticationError, RateLimitError
from pydantic import ValidationError

from .async_calls import batch
from .client import client
from .config import Settings, settings
from .errors import call_with_retry
from .offline import OfflineAPI, TASK
from .schemas import parse_task, BusinessRuleError, CompletionRejected
from .streaming import collect
from .structured import extract, checked_tool
from .__main__ import parser


class ValidationTests(unittest.TestCase):
    def test_valid_task(self):
        task = parse_task(json.dumps(TASK))
        self.assertEqual(task.intent, "knowledge_qa")
        self.assertEqual(task.entities[0].name, "Java")

    def test_json_schema_and_business_fail_separately(self):
        with self.assertRaises(json.JSONDecodeError): parse_task('{"intent":')
        with self.assertRaises(ValidationError): parse_task('{"intent":"knowledge_qa"}')
        with self.assertRaises(BusinessRuleError): parse_task(json.dumps({**TASK, "intent": "unknown"}))

    def test_strict_types_enums_and_extra_fields(self):
        for patch_value in [{"needs_clarification": "false"}, {"intent": "admin"}, {"permission": "admin"}]:
            with self.subTest(patch_value=patch_value), self.assertRaises(ValidationError):
                parse_task(json.dumps({**TASK, **patch_value}))

    def test_clarification_contract(self):
        task = {**TASK, "intent": "unknown", "needs_clarification": True,
                "clarification_question": "你希望查询还是修改资料？"}
        self.assertTrue(parse_task(json.dumps(task)).needs_clarification)
        for patch_value in [{"needs_clarification": True}, {"clarification_question": "多余的问题"}]:
            with self.assertRaises(BusinessRuleError): parse_task(json.dumps({**TASK, **patch_value}))


class SDKTests(unittest.TestCase):
    def test_all_structured_paths_send_distinct_wire_options(self):
        for mode in ["prompt", "json", "schema", "tool", "langchain"]:
            with self.subTest(mode=mode):
                api = OfflineAPI()
                task, meta = extract(Settings(), mode=mode, api=api)
                self.assertEqual(task.intent, "knowledge_qa")
                self.assertEqual(api.calls, 1)
                sent = api.requests[0]
                if mode == "prompt": self.assertNotIn("response_format", sent)
                elif mode == "tool":
                    self.assertEqual(sent["tool_choice"]["function"]["name"], "submit_intent")
                else:
                    expected = "json_object" if mode == "json" else "json_schema"
                    self.assertEqual(sent["response_format"]["type"], expected)
                self.assertEqual(meta["finish_reason"], "tool_calls" if mode == "tool" else "stop")

    def test_refusal_and_truncation_are_rejected(self):
        for scenario in ["refusal", "truncated"]:
            with self.subTest(scenario=scenario), self.assertRaises(CompletionRejected):
                extract(Settings(), mode="schema", api=OfflineAPI(scenario))

    def test_unknown_tool_name_rejected_before_execution(self):
        from .offline import completion
        from openai.types.chat import ChatCompletion
        payload = completion(None, finish="tool_calls", tool_calls=[{
            "id": "call-1", "type": "function", "function": {"name": "delete_server", "arguments": "{}"}}])
        with self.assertRaises(CompletionRejected): checked_tool(ChatCompletion.model_validate(payload))

    def test_stream_accepts_usage_only_tail(self):
        with client(Settings()) as (sdk, _):
            with sdk.chat.completions.create(model="offline", messages=[], stream=True) as stream:
                result = collect(stream)
        self.assertEqual(result["text"], "流式输出。")
        self.assertEqual(result["usage"]["total_tokens"], 85)
        self.assertEqual(result["finish_reason"], "stop")

    def test_stream_without_finish_is_not_success(self):
        with client(Settings(), api=OfflineAPI("stream_interrupted")) as (sdk, _):
            with sdk.chat.completions.create(model="offline", messages=[], stream=True) as stream:
                with self.assertRaises(CompletionRejected): collect(stream)

    def test_retry_transient_failure_once(self):
        api = OfflineAPI("transient")
        with client(Settings(), api=api) as (sdk, _):
            result = call_with_retry(sdk, Settings(), sleep=lambda _: None)
        self.assertEqual(api.calls, 2)
        self.assertEqual(result.choices[0].finish_reason, "stop")

    def test_permanent_error_not_retried(self):
        api = OfflineAPI("auth")
        with client(Settings(), api=api) as (sdk, _):
            with self.assertRaises(AuthenticationError): call_with_retry(sdk, Settings(), sleep=lambda _: None)
        self.assertEqual(api.calls, 1)

    def test_retry_has_hard_attempt_limit(self):
        api = OfflineAPI("rate_limit")
        with client(Settings(), api=api) as (sdk, _):
            with self.assertRaises(RateLimitError): call_with_retry(sdk, Settings(), attempts=2, sleep=lambda _: None)
        self.assertEqual(api.calls, 2)

    def test_responses_uses_different_endpoint_and_envelope(self):
        with client(Settings()) as (sdk, api):
            result = sdk.responses.create(model="offline", input="hello", max_output_tokens=128)
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.output_text, "Responses 离线响应。")
        self.assertIn("input", api.requests[0])
        self.assertNotIn("messages", api.requests[0])

    def test_async_batch_returns_indexed_results(self):
        result = asyncio.run(batch(Settings(), ["a", "b", "c"], concurrency=2))
        self.assertEqual([r["index"] for r in result], [0, 1, 2])
        self.assertTrue(all(r["ok"] for r in result))

    def test_offline_configuration_never_loads_env(self):
        with patch("experiments.chapter02_model.k01.config.load_dotenv") as load:
            cfg = settings(parser().parse_args(["basic"]))
            self.assertFalse(cfg.live)
            load.assert_not_called()

    def test_comparison_detects_semantically_wrong_valid_output(self):
        from .compare import semantic_match
        task = parse_task(json.dumps(TASK))
        sample = {"intent": "resume_optimize", "entities": [], "constraints": [], "needs_clarification": False}
        self.assertFalse(semantic_match(task, sample))

    def test_tool_result_correlates_with_call_before_final_answer(self):
        from .tools import roundtrip
        api = OfflineAPI()
        result = roundtrip(Settings(), api=api)
        self.assertEqual(api.calls, 2)
        messages = api.requests[1]["messages"]
        call = messages[-2]["tool_calls"][0]
        self.assertEqual(messages[-1]["role"], "tool")
        self.assertEqual(messages[-1]["tool_call_id"], call["id"])
        self.assertEqual(result["tool_result"]["concept"], "线程")
        self.assertEqual(api.requests[1]["tool_choice"], "none")

    def test_readonly_tool_rejects_invalid_arguments(self):
        from .tools import lookup_concept
        with self.assertRaises(ValidationError): lookup_concept('{"name":"删除文件"}')
        with self.assertRaises(ValidationError): lookup_concept('{"name":"线程","shell":"whoami"}')


if __name__ == "__main__":
    unittest.main()
