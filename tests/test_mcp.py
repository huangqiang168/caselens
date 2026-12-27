"""MCP stdio 协议测试"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp_server import handle_request  # noqa: E402


def call(method, params=None, msg_id=1):
    return handle_request({"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}})


class TestMCP(unittest.TestCase):
    def test_initialize(self):
        res = call("initialize", {"protocolVersion": "2024-11-05"})["result"]
        self.assertEqual(res["serverInfo"]["name"], "caselens")
        self.assertTrue(res["capabilities"]["tools"])

    def test_tools_list(self):
        tools = call("tools/list")["result"]["tools"]
        names = {t["name"] for t in tools}
        self.assertIn("ask_case", names)
        self.assertIn("get_timeline", names)
        self.assertGreaterEqual(len(tools), 7)

    def test_notification_returns_none(self):
        self.assertIsNone(handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def test_unknown_method(self):
        self.assertEqual(call("no/such")["error"]["code"], -32601)

    def test_list_cases_and_summary(self):
        cases = json.loads(call("tools/call", {"name": "list_cases"})["result"]["content"][0]["text"])
        self.assertIn("case_001_contract", [c["id"] for c in cases["cases"]])
        summary = json.loads(call("tools/call", {
            "name": "get_case_summary", "arguments": {"case": "case_001_contract"}
        })["result"]["content"][0]["text"])
        self.assertEqual(summary["stats"]["documents"], 4)

    def test_ask_case_masks_sensitive(self):
        res = call("tools/call", {
            "name": "ask_case",
            "arguments": {"case": "case_001_contract", "question": "合同总额是多少？"}
        })["result"]["content"][0]["text"]
        data = json.loads(res)
        self.assertIn("合同总额", data["answer"])
        self.assertNotIn("13800138000", data["answer"])
        self.assertTrue(data["citations"])

    def test_path_traversal_blocked(self):
        res = call("tools/call", {
            "name": "get_timeline", "arguments": {"case": "../../etc"}
        })
        self.assertTrue(res["result"]["isError"])
        self.assertIn("非法", res["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
