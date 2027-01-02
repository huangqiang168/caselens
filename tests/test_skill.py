"""Skill 入口脚本测试"""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "caselens-review" / "scripts" / "review.py"
SAMPLE = ROOT / "samples" / "case_001_contract"


class TestSkill(unittest.TestCase):
    def test_report_mode(self):
        p = subprocess.run([sys.executable, str(SCRIPT), str(SAMPLE)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("智能审阅报告", p.stdout)
        self.assertNotIn("13800138000", p.stdout)

    def test_ask_mode(self):
        p = subprocess.run([sys.executable, str(SCRIPT), str(SAMPLE), "--ask", "合同总额是多少？"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("出处：", p.stdout)
        self.assertNotIn("13800138000", p.stdout)


if __name__ == "__main__":
    unittest.main()
