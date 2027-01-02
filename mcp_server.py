#!/usr/bin/env python3
"""CaseLens MCP Server（零依赖 stdio JSON-RPC 2.0）。

支持 MCP 标准的 initialize / tools/list / tools/call，
可直接配置到 WorkBuddy、Claude Code、Cursor 等 MCP 客户端。
所有工具只读取本地 samples/ 下的虚构或已授权材料，不联网、不落盘。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# MCP stdio 统一使用 UTF-8，避免 Windows 默认编码破坏中文 JSON-RPC
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")

from caselens import __version__
from caselens.analyzer import analyze, analyze_folder, load_documents
from caselens.loaders import OptionalDependencyError
from caselens.rag import BM25Index, answer_question, chunk_documents
from caselens.vector import vector_search

BASE_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = BASE_DIR / "samples" if (BASE_DIR / "samples").is_dir() else Path.cwd() / "samples"
SAFE_CASE_ID = re.compile(r"^[A-Za-z0-9_-]+$")

TOOLS = [
    {
        "name": "list_cases",
        "description": "列出本地 samples 目录中的案卷（示例均为虚构材料）",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_case_summary",
        "description": "审阅指定案卷，返回统计、摘要与疑点提示",
        "inputSchema": {
            "type": "object",
            "properties": {"case": {"type": "string", "description": "案卷文件夹名"}},
            "required": ["case"],
        },
    },
    {
        "name": "get_timeline",
        "description": "获取指定案卷的跨材料时间轴",
        "inputSchema": {
            "type": "object",
            "properties": {"case": {"type": "string"}},
            "required": ["case"],
        },
    },
    {
        "name": "get_issues",
        "description": "获取指定案卷的疑点与待复核事项（含原文依据）",
        "inputSchema": {
            "type": "object",
            "properties": {"case": {"type": "string"}},
            "required": ["case"],
        },
    },
    {
        "name": "get_kg",
        "description": "获取语义知识图谱：时间/人物/公司/地点/金额五类实体，带关系标签与原文依据",
        "inputSchema": {
            "type": "object",
            "properties": {
                "case": {"type": "string"},
                "kind": {"type": "string", "enum": ["date", "person", "org", "location", "amount"],
                         "description": "可选：只返回与该类型实体相关的边"},
                "relation": {"type": "string", "description": "可选：只返回指定关系，如 合同总额、付款、到访"},
                "limit": {"type": "integer", "default": 40, "description": "最多返回的边数"},
            },
            "required": ["case"],
        },
    },
    {
        "name": "search_case",
        "description": "在案卷中检索相关原文片段（默认 BM25，可选 vector）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "case": {"type": "string"},
                "question": {"type": "string"},
                "top_k": {"type": "integer", "default": 3},
                "mode": {"type": "string", "enum": ["bm25", "vector"], "default": "bm25"},
            },
            "required": ["case", "question"],
        },
    },
    {
        "name": "ask_case",
        "description": "基于案卷回答问题，回答附原文出处；仅基于虚构或已授权材料",
        "inputSchema": {
            "type": "object",
            "properties": {
                "case": {"type": "string"},
                "question": {"type": "string"},
                "top_k": {"type": "integer", "default": 3},
                "mode": {"type": "string", "enum": ["bm25", "vector"], "default": "bm25"},
            },
            "required": ["case", "question"],
        },
    },
    {
        "name": "analyze_text",
        "description": "直接审阅粘贴的多份文本（不落盘），返回摘要、要素与疑点",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "default": "临时文本审阅"},
                "files": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"name": {"type": "string"}, "content": {"type": "string"}},
                        "required": ["content"],
                    },
                },
            },
            "required": ["files"],
        },
    },
]


def _case_folder(case: str) -> Path:
    if not SAFE_CASE_ID.match(str(case)):
        raise ValueError("非法的案卷编号，仅允许字母、数字、下划线和连字符")
    folder = SAMPLES_DIR / case
    if not folder.is_dir():
        raise ValueError(f"找不到案卷：{case}，可先调用 list_cases 查看可用案卷")
    return folder


def _search_fn(mode: str):
    return vector_search if mode == "vector" else None


def dispatch(name: str, args: dict) -> dict:
    """执行一个 MCP 工具，返回可 JSON 序列化的结果。"""
    args = args or {}
    if name == "list_cases":
        cases = [
            {"id": p.name, "files": len([f for f in p.iterdir() if f.is_file()])}
            for p in sorted(SAMPLES_DIR.iterdir())
            if p.is_dir() and SAFE_CASE_ID.match(p.name)
        ]
        return {"cases": cases, "note": "所有内置案卷均为虚构示例"}

    if name == "get_case_summary":
        result = analyze_folder(_case_folder(args.get("case", "")))
        return {
            "case": result.case_id, "summary": result.summary, "stats": result.stats,
            "topics": result.topics, "persons": result.persons,
            "organizations": result.organizations, "issues": result.issues,
        }

    if name == "get_timeline":
        result = analyze_folder(_case_folder(args.get("case", "")))
        return {"case": result.case_id, "timeline": result.timeline}

    if name == "get_issues":
        result = analyze_folder(_case_folder(args.get("case", "")))
        return {"case": result.case_id, "issues": result.issues}

    if name == "get_kg":
        result = analyze_folder(_case_folder(args.get("case", "")))
        kg = result.kg
        edges = kg["edges"]
        kind = str(args.get("kind") or "")
        relation = str(args.get("relation") or "")
        if kind:
            edges = [e for e in edges if e["source"].startswith(kind + ":") or e["target"].startswith(kind + ":")]
        if relation:
            edges = [e for e in edges if e["relation"] == relation]
        limit = min(120, max(1, int(args.get("limit") or 40)))
        edges = edges[:limit]
        used = {e["source"] for e in edges} | {e["target"] for e in edges}
        return {
            "case": result.case_id,
            "stats": kg["stats"],
            "relation_counts": kg["relation_counts"],
            "kind_labels": kg["kind_labels"],
            "nodes": [n for n in kg["nodes"] if n["id"] in used],
            "edges": edges,
            "note": "每条边的 evidence 为来源文件与原文依据；实体与原文均已脱敏",
        }

    if name in ("search_case", "ask_case"):
        docs = load_documents(_case_folder(args.get("case", "")))
        question = str(args.get("question") or "").strip()
        if not question:
            raise ValueError("question 不能为空")
        mode = str(args.get("mode") or "bm25")
        top_k = min(8, max(1, int(args.get("top_k") or 3)))
        if name == "ask_case":
            return answer_question(question, docs, top_k=top_k, search_fn=_search_fn(mode))
        chunks = chunk_documents(docs)
        if mode == "vector":
            hits = vector_search(question, chunks, top_k)
        else:
            hits = BM25Index(chunks).search(question, top_k)
        # 检索前同样做脱敏
        from caselens.extractor import mask_sensitive
        hits = [{**h, "text": mask_sensitive(h["text"])[0]} for h in hits]
        return {"case": args.get("case"), "mode": mode, "hits": hits}

    if name == "analyze_text":
        from caselens.extractor import Document
        files = args.get("files") or []
        docs = [
            Document(name=str(f.get("name") or f"材料{i + 1}.txt"), text=str(f.get("content") or ""))
            for i, f in enumerate(files)
        ]
        if not any(d.text.strip() for d in docs):
            raise ValueError("files 中至少需要一段非空文本")
        result = analyze(docs, case_id="pasted", case_title=str(args.get("title") or "临时文本审阅"))
        return {"summary": result.summary, "stats": result.stats, "issues": result.issues,
                "timeline": result.timeline, "persons": result.persons}

    raise KeyError(f"未知工具：{name}")


def handle_request(message: dict) -> dict | None:
    """处理一条 JSON-RPC 消息；通知类消息返回 None。"""
    method = message.get("method")
    msg_id = message.get("id")
    params = message.get("params") or {}

    if msg_id is None:
        return None

    try:
        if method == "initialize":
            result = {
                "protocolVersion": str(params.get("protocolVersion") or "2024-11-05"),
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "caselens", "version": __version__},
            }
        elif method in ("ping", "notifications/initialized"):
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            tool_name = str(params.get("name") or "")
            try:
                payload = dispatch(tool_name, params.get("arguments") or {})
                result = {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]}
            except (KeyError, ValueError, OptionalDependencyError) as exc:
                result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": msg_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    except Exception as exc:  # noqa: BLE001
        return {"jsonrpc": "2.0", "id": msg_id,
                "error": {"code": -32603, "message": f"Internal error: {exc}"}}


def serve() -> None:
    """按 MCP stdio 规范逐行读取请求、逐行输出响应（日志一律走 stderr）。"""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps(
                {"jsonrpc": "2.0", "id": None,
                 "error": {"code": -32700, "message": "Parse error"}}, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        response = handle_request(message)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    serve()
