"""自定义规则与词表配置测试（v0.7）"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from caselens import checks, config, extractor  # noqa: E402
from caselens.analyzer import analyze  # noqa: E402


class TestConfig(unittest.TestCase):
    def setUp(self):
        config.clear_cache()

    def tearDown(self):
        config.clear_cache()

    def test_defaults_match_legacy_constants(self):
        rules = config.load_rules()
        self.assertEqual(rules["amount_labels"], checks.AMOUNT_LABELS)
        self.assertEqual(rules["date_event_keywords"], checks.DATE_EVENT_KEYWORDS)
        self.assertEqual(rules["topics"], extractor.TOPIC_KEYWORDS)
        self.assertEqual(rules["high_frequency_threshold"], 3)

    def test_partial_override_via_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "my_rules.json"
            path.write_text(json.dumps({
                "amount_labels": ["质保金"],
                "high_frequency_threshold": 1,
            }, ensure_ascii=False), encoding="utf-8")
            with patch.dict(os.environ, {config.ENV_NAME: str(path)}):
                rules = config.load_rules()
                self.assertEqual(rules["amount_labels"], ["质保金"])
                self.assertEqual(rules["high_frequency_threshold"], 1)
                self.assertEqual(rules["topics"], extractor.TOPIC_KEYWORDS)

    def test_custom_rules_affect_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rules.json"
            path.write_text(json.dumps({
                "amount_labels": ["质保金"],
                "topics": {"保密协议": ["保密", "竞业"]},
                "high_frequency_threshold": 1,
            }, ensure_ascii=False), encoding="utf-8")
            docs = [
                extractor.Document(name="a.txt", text="2026年3月1日，甲方经办人张某签订保密协议，质保金人民币10万元。"),
                extractor.Document(name="b.txt", text="2026年4月1日，甲方经办人张某确认质保金人民币12万元，涉及保密条款。"),
            ]
            with patch.dict(os.environ, {config.ENV_NAME: str(path)}):
                result = analyze(docs, case_id="custom", case_title="自定义规则")
                titles = [i["title"] for i in result.issues]
                self.assertIn("「质保金」金额不一致", titles)
                self.assertIn("保密协议", result.topics)
                self.assertTrue(any("高频主体" in t for t in titles))

    def test_missing_and_invalid_rules(self):
        with patch.dict(os.environ, {config.ENV_NAME: "C:/nonexistent/caselens_rules.json"}):
            with self.assertRaises(FileNotFoundError):
                config.load_rules()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(ValueError):
                config.load_rules(path)

    def test_rules_source_desc(self):
        with patch.dict(os.environ, {config.ENV_NAME: "my.json"}):
            self.assertIn("my.json", config.rules_source())


if __name__ == "__main__":
    unittest.main()
