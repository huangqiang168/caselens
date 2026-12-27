"""可选向量检索后端：本地确定性向量 + chromadb，默认不启用、无需下载模型。

未安装 chromadb 时抛出 OptionalDependencyError，自动回退到 rag.BM25Index。
"""

from __future__ import annotations

import hashlib
import math

from .loaders import OptionalDependencyError
from .rag import tokenize

DIM = 128


class OfflineHashEmbedding:
    """纯本地确定性向量：字符二元词哈希，不联网、不下载嵌入模型。

    适合做词面相似检索；若需要语义向量，可在此替换为本地 Ollama embedding。
    """

    def __call__(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    @staticmethod
    def _embed(text: str) -> list[float]:
        tokens = tokenize(text, bigrams_only=True)
        vec = [0.0] * DIM
        for token in tokens:
            digest = hashlib.md5(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % DIM
            vec[idx] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


def is_available() -> bool:
    try:
        import chromadb  # noqa: F401
        return True
    except ImportError:
        return False


def vector_search(question: str, chunks: list[dict], top_k: int = 3) -> list[dict]:
    """使用 chromadb 做本地向量检索；未安装时给出清晰提示。"""
    try:
        import chromadb
        from chromadb.config import Settings
    except ImportError as exc:
        raise OptionalDependencyError(
            "向量检索需要额外安装 chromadb：在终端运行 pip install chromadb "
            "（默认 BM25 关键词检索无需安装即可使用）"
        ) from exc

    if not chunks:
        return []
    embedder = OfflineHashEmbedding()
    client = chromadb.Client(Settings(anonymized_telemetry=False))
    collection = client.create_collection(
        name="caselens_chunks",
        embedding_function=embedder,
        metadata={"hnsw:space": "cosine"},
    )
    collection.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[{"source": c["source"]} for c in chunks],
    )
    result = collection.query(
        query_texts=[question],
        n_results=min(top_k, len(chunks)),
    )
    ids = (result.get("ids") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    by_id = {c["id"]: c for c in chunks}
    hits = []
    for chunk_id, distance in zip(ids, distances):
        if chunk_id in by_id:
            hits.append({**by_id[chunk_id], "score": round(1.0 - float(distance), 3)})
    return hits
