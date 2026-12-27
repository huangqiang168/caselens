"""文档读取器测试：python -m unittest discover -s tests -v"""

import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from caselens.loaders import (  # noqa: E402
    OptionalDependencyError,
    read_bytes_as_text,
    read_document,
    read_pdf_bytes,
    safe_filename,
)

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class TestLoaders(unittest.TestCase):
    def test_docx_zero_dependency(self):
        text = read_document(SAMPLES / "case_001_contract" / "04_补充协议.docx")
        self.assertIn("补充协议确认函", text)
        self.assertIn("49万元", text)
        self.assertIn("13800138002", text)

    def test_plain_text_with_bom(self):
        text = read_bytes_as_text("a.txt", "\ufeff2026年3月10日，甲方签约".encode("utf-8"))
        self.assertTrue(text.startswith("2026年3月10日"))

    def test_unsupported_and_oversize(self):
        with self.assertRaises(ValueError):
            read_bytes_as_text("a.xlsx", b"abc")
        with self.assertRaises(ValueError):
            read_bytes_as_text("big.txt", b"x" * (21 * 1024 * 1024))

    def test_pdf_missing_dependency_message(self):
        with patch.dict(sys.modules, {"pypdf": None, "PyPDF2": None}):
            with self.assertRaises(OptionalDependencyError) as ctx:
                read_pdf_bytes(b"%PDF-1.4 fake")
        self.assertIn("pip install pypdf", str(ctx.exception))

    def test_pdf_with_pypdf_stub(self):
        fake = types.ModuleType("pypdf")
        class FakePage:
            def extract_text(self):
                return "2026年5月1日，报案人赵某转账人民币3000元。"
        class FakeReader:
            def __init__(self, stream):
                self.is_encrypted = False
                self.pages = [FakePage()]
        fake.PdfReader = FakeReader
        with patch.dict(sys.modules, {"pypdf": fake}):
            text = read_pdf_bytes(b"%PDF-1.4 fake")
        self.assertIn("3000元", text)

    def test_safe_filename(self):
        self.assertEqual(safe_filename("../../etc/passwd"), "passwd")
        self.assertEqual(safe_filename("合同/补充协议.docx"), "补充协议.docx")


if __name__ == "__main__":
    unittest.main()
