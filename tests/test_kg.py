"""语义知识图谱（v0.6）测试：实体分类、关系标签、原文依据与脱敏。"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from caselens.analyzer import analyze, analyze_folder  # noqa: E402
from caselens.extractor import Document, mask_sensitive  # noqa: E402
from caselens.kg import KIND_LABEL, build_kg  # noqa: E402
from caselens.report import to_markdown  # noqa: E402
from mcp_server import handle_request  # noqa: E402

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def mcp_call(name, arguments=None):
    res = handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                          "params": {"name": name, "arguments": arguments or {}}})
    return json.loads(res["result"]["content"][0]["text"])


class TestKG(unittest.TestCase):
    def test_five_kinds_and_labeled_edges(self):
        docs = [Document(name="测试.txt", text=(
            "2026年3月10日，星河科技有限公司与云帆贸易有限公司在杭州市签订合同，"
            "合同总额为人民币52万元，甲方经办人张某记录。\n"
            "2026年3月20日，甲方财务向乙方账户付款人民币20万元，作为首期款。\n"
            "联系人电话 13800138000（虚构测试号码）。"
        ))]
        clean = [Document(name=d.name, text=mask_sensitive(d.text)[0]) for d in docs]
        kg = build_kg(clean)
        kinds = {n["kind"] for n in kg["nodes"]}
        self.assertIn("date", kinds)
        self.assertIn("person", kinds)
        self.assertIn("org", kinds)
        self.assertIn("location", kinds)
        self.assertIn("amount", kinds)
        self.assertEqual(set(KIND_LABEL), set(kg["kind_labels"]))
        relations = {e["relation"] for e in kg["edges"]}
        self.assertIn("签约", relations)
        self.assertTrue(relations & {"合同总额", "付款", "涉及金额"})
        for edge in kg["edges"]:
            self.assertIn("relation", edge)
            self.assertTrue(edge["evidence"])
            self.assertIn("[测试.txt]", edge["evidence"][0])
            self.assertNotIn("13800138000", json.dumps(edge, ensure_ascii=False))
        self.assertEqual(kg["stats"]["nodes"], len(kg["nodes"]))
        self.assertEqual(kg["stats"]["edges"], len(kg["edges"]))

    def test_location_role_not_overlabeled(self):
        """参会城市不应被误标成「交货至」。"""
        docs = [Document(name="笔录.txt", text=(
            "2026年3月18日，乙方联系人李某在上海市参加项目对接会，确认交货地点为杭州市滨江区星河大厦。"
        ))]
        kg = build_kg(docs)
        rels = {(e["source"], e["target"], e["relation"]) for e in kg["edges"]}
        self.assertIn(("person:李某", "location:上海市", "到访"), rels)
        self.assertIn(("person:李某", "location:杭州市", "交货至"), rels)
        self.assertNotIn(("person:李某", "location:上海市", "交货至"), rels)

    def test_analyzer_exposes_kg(self):
        result = analyze_folder(SAMPLES / "case_001_contract")
        for key in ("kg_nodes", "kg_edges", "kg_relations"):
            self.assertIn(key, result.stats)
        self.assertGreater(result.stats["kg_nodes"], 10)
        self.assertGreater(result.stats["kg_relations"], 5)
        d = result.to_dict()
        self.assertIn("kg", d)
        self.assertEqual(d["kg"], result.kg)

    def test_report_contains_relation_list(self):
        report = to_markdown(analyze_folder(SAMPLES / "case_001_contract"))
        self.assertIn("语义关系清单", report)
        self.assertIn("关系类型", report)
        self.assertIn("依据：", report)

    def test_mcp_get_kg(self):
        data = mcp_call("get_kg", {"case": "case_001_contract", "limit": 10})
        self.assertEqual(data["case"], "case_001_contract")
        self.assertEqual(len(data["edges"]), 10)
        self.assertTrue(all(e["evidence"] for e in data["edges"]))
        self.assertIn("kind_labels", data)
        filtered = mcp_call("get_kg", {"case": "case_001_contract", "kind": "amount", "limit": 100})
        self.assertTrue(all(e["source"].startswith("amount:") or e["target"].startswith("amount:")
                            for e in filtered["edges"]))
        by_rel = mcp_call("get_kg", {"case": "case_001_contract", "relation": "合同总额", "limit": 100})
        self.assertTrue(all(e["relation"] == "合同总额" for e in by_rel["edges"]))

    def test_kg_on_pasted_text(self):
        result = analyze([Document(name="a.txt", text="2026年6月1日，报案人赵某付款人民币1000元。")],
                         case_id="pasted", case_title="临时文本审阅")
        self.assertIn("kg", result.to_dict())
        self.assertGreater(result.stats["kg_nodes"], 1)


if __name__ == "__main__":
    unittest.main()
