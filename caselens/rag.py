"""RAG 检索问答：默认零依赖（中文二元词 + BM25），回答必带原文出处。

可选增强：安装 chromadb 后可用向量检索；连接本地 Ollama 后可用模型生成自然语言回答。
默认模式完全离线、不联网、不需要大模型。
"""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from urllib.request import Request, urlopen

from .extractor import Document, mask_sensitive, split_sentences

CJK_RE = re.compile(r"[\u4e00-\u9fa5]+")
WORD_RE = re.compile(r"[a-z0-9]{2,}")


def tokenize(text: str, bigrams_only: bool = False) -> list[str]:
    """中文按二元词切分（如「付款条件」→ 付款/款条/条件），英文数字按词切分。"""
    lowered = text.lower()
    tokens: list[str] = WORD_RE.findall(lowered)
    for run in CJK_RE.findall(lowered):
        if len(run) == 1:
            if not bigrams_only:
                tokens.append(run)
            continue
        tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
        if not bigrams_only:
            tokens.extend(run)
    return tokens


def chunk_documents(documents: list[Document], chunk_size: int = 220,
                    overlap: int = 1) -> list[dict]:
    """把材料按句切块，保留来源文件名，便于引用溯源。"""
    chunks: list[dict] = []
    for doc in documents:
        sentences = split_sentences(doc.text)
        if not sentences:
            continue
        buffer: list[str] = []
        length = 0
        idx = 1
        for sentence in sentences:
            if buffer and length + len(sentence) > chunk_size:
                chunks.append({
                    "id": f"{doc.name}#{idx}",
                    "source": doc.name,
                    "text": " ".join(buffer),
                    "index": idx,
                })
                idx += 1
                buffer = buffer[-overlap:] if overlap else []
                length = sum(len(s) for s in buffer)
            buffer.append(sentence)
            length += len(sentence)
        if buffer:
            chunks.append({
                "id": f"{doc.name}#{idx}",
                "source": doc.name,
                "text": " ".join(buffer),
                "index": idx,
            })
    return chunks


class BM25Index:
    """纯标准库实现的 BM25 检索器，适合中文短文本与案卷材料。"""

    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.n = len(chunks)
        self.avg_len = sum(len(c["text"]) for c in chunks) / self.n if self.n else 0.0
        self.tf: list[Counter] = []
        self.df: Counter = Counter()
        for chunk in chunks:
            counts = Counter(tokenize(chunk["text"], bigrams_only=True))
            self.tf.append(counts)
            for token in counts:
                self.df[token] += 1

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        q_tokens = tokenize(query, bigrams_only=True)
        if not q_tokens or not self.n:
            return []
        scored: list[dict] = []
        for i, chunk in enumerate(self.chunks):
            dl = len(chunk["text"])
            score = 0.0
            for token in set(q_tokens):
                tf = self.tf[i].get(token, 0)
                if not tf:
                    continue
                idf = math.log(1 + (self.n - self.df[token] + 0.5) / (self.df[token] + 0.5))
                denom = tf + self.k1 * (1 - self.b + self.b * dl / (self.avg_len or 1.0))
                score += idf * (tf * (self.k1 + 1)) / denom
            if score > 0:
                scored.append({**chunk, "score": round(score, 3)})
        scored.sort(key=lambda item: -item["score"])
        return scored[:top_k]


def _best_sentences(chunk_text: str, q_tokens: set[str], limit: int = 2) -> list[str]:
    """在命中的块里挑出最相关的句子，避免整块照搬。"""
    sentences = split_sentences(chunk_text)
    ranked = []
    for sentence in sentences:
        if sentence.startswith("【") or sentence.startswith("材料名称") or sentence.startswith("备注："):
            continue
        tokens = set(tokenize(sentence, bigrams_only=True))
        overlap = len(tokens & q_tokens)
        if overlap:
            ranked.append((overlap, sentence[:180]))
    ranked.sort(key=lambda x: -x[0])
    return [s for _, s in ranked[:limit]] or [s[:180] for s in sentences[:1]]


def _ollama_answer(question: str, hits: list[dict]) -> str | None:
    """可选：把检索到的片段交给本地 Ollama 生成回答，失败则返回 None 降级。"""
    host = os.environ.get("CASEENS_OLLAMA_HOST", "http://127.0.0.1:11434")
    model = os.environ.get("CASEENS_OLLAMA_MODEL", "qwen2.5:7b")
    context = "\n\n".join(
        f"[{i + 1}] 来源：{h['source']}\n{h['text']}" for i, h in enumerate(hits)
    )
    prompt = (
        "你是案卷文档审阅助手。只能依据下面提供的材料片段回答问题，"
        "不要编造任何事实；每个结论后用 [来源:文件名] 标注出处；"
        "如材料不足以回答，请直接说明。\n\n"
        f"材料片段：\n{context}\n\n问题：{question}\n回答："
    )
    try:
        req = Request(
            f"{host}/api/generate",
            data=json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
            return str(data.get("response") or "").strip() or None
    except Exception:  # noqa: BLE001
        return None


def answer_question(question: str, documents: list[Document], top_k: int = 3,
                    use_ollama: bool = False, search_fn=None) -> dict:
    """基于材料回答问题，返回答案与逐条出处引用。"""
    question = question.strip()
    if not question:
        return {"question": "", "answer": "请输入问题。", "citations": [], "mode": "none"}
    # 防御性脱敏：检索与回答仅基于脱敏文本
    clean_docs = [Document(name=d.name, text=mask_sensitive(d.text)[0]) for d in documents]
    chunks = chunk_documents(clean_docs)
    if search_fn is not None:
        hits = search_fn(question, chunks, top_k)
    else:
        hits = BM25Index(chunks).search(question, top_k)

    if not hits:
        return {
            "question": question,
            "answer": "在现有材料中没有检索到与该问题直接相关的内容。可尝试更换关键词，或确认材料是否已导入。",
            "citations": [],
            "mode": "extractive",
            "chunk_count": len(chunks),
        }

    citations = [
        {
            "source": h["source"],
            "chunk_id": h["id"],
            "score": h.get("score"),
            "snippet": h["text"][:220],
        }
        for h in hits
    ]
    mode = "extractive"
    if use_ollama:
        generated = _ollama_answer(question, hits)
        if generated:
            answer = generated
            mode = "ollama"

    if mode == "extractive":
        q_tokens = set(tokenize(question, bigrams_only=True))
        lines = ["根据材料中检索到的相关片段整理（仅供参考，请核对原文）：", ""]
        for idx, hit in enumerate(hits, start=1):
            best = _best_sentences(hit["text"], q_tokens)
            lines.append(f"{idx}. {'; '.join(best)}  [来源：{hit['source']}]")
        lines.append("")
        lines.append("提示：以上为原文摘录与检索结果，不构成事实认定或法律意见。")
        answer = "\n".join(lines)

    safe_answer, _ = mask_sensitive(answer)
    return {
        "question": question,
        "answer": safe_answer,
        "citations": citations,
        "mode": mode,
        "chunk_count": len(chunks),
    }
