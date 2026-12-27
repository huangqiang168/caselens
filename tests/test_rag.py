"""RAG 与向量后端测试"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from caselens.extractor import Document  # noqa: E402
from caselens.loaders import OptionalDependencyError  # noqa: E402
from caselens.rag import BM25Index, answer_question, chunk_documents, tokenize  # noqa: E402
from caselens.vector import DIM, OfflineHashEmbedding, vector_search  # noqa: E402


class TestRAG(unittest.TestCase):
    def setUp(self):
        self.docs = [
            Document(name="01_合同.txt", text=(
                "2026年3月10日，甲方与乙方签订设备采购合同，合同总额人民币48.5万元。"
                "2026年3月12日，经办人张某记录合同总额为人民币52万元。联系人电话 13800138000。"
            )),
            Document(name="02_笔录.txt", text=(
                "2026年3月18日，李某在上海市参加项目对接会，确认交货地点为杭州市。"
            )),
        ]

    def test_tokenize_chinese_bigrams(self):
        self.assertIn("付款", tokenize("付款条件", bigrams_only=True))
        self.assertIn("条件", tokenize("付款条件", bigrams_only=True))

    def test_chunk_and_bm25(self):
        chunks = chunk_documents(self.docs)
        self.assertEqual(len(chunks), 2)
        self.assertTrue(all("source" in c and "text" in c for c in chunks))
        hits = BM25Index(chunks).search("合同总额", top_k=2)
        self.assertTrue(hits)
        self.assertIn("01_合同.txt", hits[0]["source"])

    def test_answer_with_citations_and_masking(self):
        result = answer_question("合同总额是多少？", self.docs)
        self.assertIn("48.5万元", result["answer"])
        self.assertNotIn("13800138000", result["answer"])
        self.assertTrue(result["citations"])
        self.assertEqual(result["mode"], "extractive")

    def test_no_match(self):
        result = answer_question("火星基地的预算是多少？", self.docs)
        self.assertIn("没有检索到", result["answer"])
        self.assertEqual(result["citations"], [])

    def test_vector_backend_optional(self):
        emb = OfflineHashEmbedding()
        v = emb.embed_query("合同总额")
        self.assertEqual(len(v), DIM)
        with patch.dict(sys.modules, {"chromadb": None}):
            with self.assertRaises(OptionalDependencyError) as ctx:
                vector_search("合同总额", chunk_documents(self.docs))
        self.assertIn("pip install chromadb", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
