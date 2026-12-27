"""核心功能单元测试：python -m unittest discover -s tests -v"""

import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from caselens.analyzer import analyze, analyze_folder
from caselens.extractor import Document, extract_entities, mask_sensitive, parse_amount
from caselens.report import to_json, to_markdown

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class TestExtractor(unittest.TestCase):
    def test_mask_sensitive(self):
        text = "联系人电话 13800138000，身份证 110101199001019999，卡号 6222020000000000123"
        masked, records = mask_sensitive(text)
        self.assertNotIn("13800138000", masked)
        self.assertNotIn("110101199001019999", masked)
        self.assertNotIn("6222020000000000123", masked)
        self.assertEqual(len(records), 3)

    def test_amount_parse(self):
        self.assertEqual(parse_amount("48.5", "万元"), 485000.0)
        self.assertEqual(parse_amount("3000", "元"), 3000.0)

    def test_entity_extraction(self):
        text = "2026年3月10日，甲方联系人张某在杭州市签订合同，合同总额人民币48.5万元。"
        result = extract_entities(text)
        self.assertIn("张某", [p["name"] for p in result["persons"]])
        self.assertIn("杭州市", [l["name"] for l in result["locations"]])
        self.assertIn("2026-03-10", result["dates"])
        self.assertEqual(result["amounts"][0]["value"], 485000.0)
        self.assertIn("合同纠纷", result["topics"])


class TestAnalyzer(unittest.TestCase):
    def test_sample_contract(self):
        result = analyze_folder(SAMPLES / "case_001_contract")
        self.assertEqual(result.stats["documents"], 4)
        self.assertGreater(result.stats["events"], 5)
        self.assertGreater(result.stats["high_issues"], 0)
        self.assertGreater(result.stats["redactions"], 0)
        self.assertTrue(any(d["name"].endswith(".docx") for d in result.documents))
        titles = [issue["title"] for issue in result.issues]
        self.assertTrue(any("合同总额" in t for t in titles))
        self.assertTrue(any("跨城市" in t for t in titles))

    def test_report_no_raw_sensitive(self):
        result = analyze_folder(SAMPLES / "case_001_contract")
        md = to_markdown(result)
        data = json.loads(to_json(result))
        self.assertNotIn("13800138000", md)
        self.assertNotIn("6222020000000000123", md)
        self.assertNotIn("13800138000", to_json(result))
        self.assertEqual(data["case_id"], result.case_id)

    def test_pasted_text(self):
        docs = [Document(name="临时.txt", text="2026年5月1日，报案人赵某转账人民币3000元。")]
        result = analyze(docs, case_id="pasted", case_title="临时审阅")
        self.assertEqual(result.stats["events"], 1)
        self.assertIn("赵某", [p["name"] for p in result.persons])


if __name__ == "__main__":
    unittest.main()
