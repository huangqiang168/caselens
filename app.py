#!/usr/bin/env python3
"""CaseLens · 案卷/文档智能审阅助手（入口文件）

常用命令：
    python app.py                     启动本地 Web 审阅界面（默认 8765 端口）
    python app.py --cli               命令行批量审阅示例案卷并生成报告
    python app.py --cli --case samples/case_001_contract
    python app.py --port 9000         换一个端口启动 Web 界面

只依赖 Python 标准库，无需 pip install，数据全程留在本机。
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

# Windows 终端默认编码可能是 cp1252/GBK，统一按 UTF-8 输出中文
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from caselens.analyzer import analyze, analyze_folder, load_documents
from caselens.extractor import Document  # noqa: F401  (兼容旧导入)
from caselens.loaders import OptionalDependencyError, read_bytes_as_text, safe_filename
from caselens.rag import answer_question
from caselens.report import to_json, to_markdown
from caselens.vector import vector_search

BASE_DIR = Path(__file__).resolve().parent
# pip 安装后模块位于 site-packages，此时回退到当前工作目录查找 samples/web
SAMPLES_DIR = BASE_DIR / "samples" if (BASE_DIR / "samples").is_dir() else Path.cwd() / "samples"
WEB_DIR = BASE_DIR / "web" if (BASE_DIR / "web").is_dir() else Path.cwd() / "web"
OUTPUT_DIR = Path.cwd() / "output"
SAFE_CASE_ID = re.compile(r"^[A-Za-z0-9_-]+$")


def list_cases() -> list[dict]:
    """列出 samples 目录下的所有示例案卷。"""
    cases = []
    if not SAMPLES_DIR.is_dir():
        return cases
    for folder in sorted(SAMPLES_DIR.iterdir()):
        if folder.is_dir() and SAFE_CASE_ID.match(folder.name):
            cases.append({
                "id": folder.name,
                "title": f"虚构示例 · {folder.name}",
                "files": len([p for p in folder.iterdir() if p.is_file()]),
            })
    return cases


def run_cli(case_path: str | None) -> None:
    """命令行模式：审阅指定目录或全部示例，输出 Markdown 与 JSON 报告。"""
    OUTPUT_DIR.mkdir(exist_ok=True)
    targets = [Path(case_path)] if case_path else sorted(
        p for p in SAMPLES_DIR.iterdir() if p.is_dir()
    )
    if not targets:
        print("没有找到可审阅的案卷目录。请指定 --case 路径，或在 samples/ 下放入示例。")
        return

    for folder in targets:
        result = analyze_folder(folder)
        md_path = OUTPUT_DIR / f"{result.case_id}_report.md"
        json_path = OUTPUT_DIR / f"{result.case_id}_report.json"
        md_path.write_text(to_markdown(result), encoding="utf-8")
        json_path.write_text(to_json(result), encoding="utf-8")
        print(f"\n=== {result.case_title} ===")
        print(result.summary)
        print(f"报告已生成：{md_path}")
        print(f"结构化数据：{json_path}")


class Handler(BaseHTTPRequestHandler):
    """极简 HTTP 服务：提供静态页面和审阅 API。"""

    def log_message(self, fmt: str, *args) -> None:
        # 只打印报错，避免刷屏
        if args and str(args[1]).startswith("5"):
            super().log_message(fmt, *args)

    def _send(self, status: int, body: bytes, content_type: str, download_name: str = "") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, data: dict, status: int = 200) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _serve_static(self, filename: str) -> None:
        target = WEB_DIR / filename
        if not target.is_file() or target.parent != WEB_DIR:
            self._send(404, b"Not Found", "text/plain; charset=utf-8")
            return
        mime = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
        }.get(target.suffix, "application/octet-stream")
        self._send(200, target.read_bytes(), mime)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            return self._serve_static("index.html")
        if path in ("/style.css", "/app.js"):
            return self._serve_static(path.lstrip("/"))
        if path == "/api/cases":
            return self._send_json({"cases": list_cases()})
        if path == "/api/analyze":
            case_id = (query.get("case") or [""])[0]
            if not SAFE_CASE_ID.match(case_id):
                return self._send_json({"error": "非法的案卷编号"}, 400)
            folder = SAMPLES_DIR / case_id
            if not folder.is_dir():
                return self._send_json({"error": "找不到该示例案卷"}, 404)
            result = analyze_folder(folder)
            return self._send_json({"result": result.to_dict(), "cases": list_cases()})
        if path == "/api/report":
            case_id = (query.get("case") or [""])[0]
            if not SAFE_CASE_ID.match(case_id):
                return self._send_json({"error": "非法的案卷编号"}, 400)
            folder = SAMPLES_DIR / case_id
            if not folder.is_dir():
                return self._send_json({"error": "找不到该示例案卷"}, 404)
            md = to_markdown(analyze_folder(folder))
            return self._send(200, md.encode("utf-8"), "text/markdown; charset=utf-8",
                              f"{case_id}_report.md")
        self._send(404, b"Not Found", "text/plain; charset=utf-8")

    def _collect_documents(self, payload: dict) -> list[Document]:
        """从请求体读取材料：可选示例案卷编号，或文件/粘贴内容列表。"""
        case_id = str(payload.get("case") or "").strip()
        if case_id:
            if not SAFE_CASE_ID.match(case_id):
                raise ValueError("非法的案卷编号")
            folder = SAMPLES_DIR / case_id
            if not folder.is_dir():
                raise ValueError("找不到该示例案卷")
            return load_documents(folder)
        docs: list[Document] = []
        for i, item in enumerate(payload.get("files") or []):
            name = safe_filename(item.get("name") or f"材料{i + 1}.txt")
            if item.get("base64"):
                raw = base64.b64decode(str(item["base64"]))
                text = read_bytes_as_text(name, raw)
            else:
                text = str(item.get("content") or "")
            docs.append(Document(name=name, text=text))
        return docs

    def do_POST(self) -> None:
        """接收粘贴文本、上传文件或问答请求（内存处理，不落盘、不联网）。"""
        path = urlparse(self.path).path
        if path not in ("/api/analyze", "/api/ask"):
            return self._send_json({"error": "接口不存在"}, 404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            docs = self._collect_documents(payload)
            if not docs or not any(d.text.strip() for d in docs):
                return self._send_json({"error": "请至少输入一段文本、选择一个文件或指定示例案卷"}, 400)
            if path == "/api/ask":
                mode = str(payload.get("mode") or "bm25")
                search_fn = vector_search if mode == "vector" else None
                answer = answer_question(
                    str(payload.get("question") or ""),
                    docs,
                    top_k=min(6, max(1, int(payload.get("top_k") or 3))),
                    use_ollama=bool(payload.get("use_ollama")),
                    search_fn=search_fn,
                )
                return self._send_json({"answer": answer, "cases": list_cases()})
            title = str(payload.get("title") or "临时文本审阅")
            result = analyze(docs, case_id="pasted", case_title=title)
            return self._send_json({"result": result.to_dict(), "cases": list_cases()})
        except OptionalDependencyError as exc:
            return self._send_json({"error": str(exc)}, 400)
        except (ValueError, UnicodeDecodeError, binascii.Error) as exc:
            return self._send_json({"error": f"文件读取失败：{exc}"}, 400)
        except Exception as exc:  # noqa: BLE001
            return self._send_json({"error": f"解析失败：{exc}"}, 400)


def start_web(port: int, host: str, open_browser: bool) -> None:
    if not WEB_DIR.is_dir():
        print("找不到 web/ 静态资源目录。pip 安装模式请从源码仓库目录运行 Web 界面，"
              "或使用 --cli / --ask 命令行模式。")
        raise SystemExit(1)
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://127.0.0.1:{port}"
    print("=" * 56)
    print(" CaseLens · 案卷/文档智能审阅助手")
    print(f" 本地界面已启动：{url}")
    print(" 全部数据在本机处理，不会上传；按 Ctrl+C 停止")
    print("=" * 56)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="CaseLens · 案卷/文档智能审阅助手")
    parser.add_argument("--cli", action="store_true", help="使用命令行模式生成报告")
    parser.add_argument("--ask", type=str, default=None, help="基于材料提问（RAG 问答，回答带出处）")
    parser.add_argument("--vector", action="store_true", help="问答使用向量检索（需安装 chromadb）")
    parser.add_argument("--case", type=str, default=None, help="指定要审阅的案卷目录或示例编号")
    parser.add_argument("--port", type=int, default=8765, help="Web 服务端口（默认 8765）")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="监听地址（默认仅本机）")
    parser.add_argument("--no-browser", action="store_true", help="启动时不自动打开浏览器")
    args = parser.parse_args()

    if args.ask:
        folder = Path(args.case) if args.case else SAMPLES_DIR / "case_001_contract"
        if not folder.is_dir() and SAFE_CASE_ID.match(args.case or ""):
            folder = SAMPLES_DIR / args.case
        docs = load_documents(folder)
        if not docs:
            print("该目录下没有可读取的材料。")
            return
        try:
            result = answer_question(
                args.ask, docs,
                search_fn=vector_search if args.vector else None,
            )
        except OptionalDependencyError as exc:
            print(exc)
            return
        print(f"\n问题：{result['question']}\n")
        print(result["answer"])
        print(f"\n出处：{len(result['citations'])} 条 | 检索模式：{result['mode']}")
    elif args.cli:
        run_cli(args.case)
    else:
        start_web(args.port, args.host, not args.no_browser)


if __name__ == "__main__":
    main()
