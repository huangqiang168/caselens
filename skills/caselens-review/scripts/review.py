#!/usr/bin/env python3
"""CaseLens Skill 调用脚本：零依赖，输入材料目录，输出 Markdown 报告或带出处问答。

用法：
    python review.py <材料目录>
    python review.py <材料目录> --ask "合同总额是多少？"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Windows 终端默认可能是 cp1252/GBK，强制 UTF-8 输出避免中文报告崩溃
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from caselens.analyzer import analyze_folder  # noqa: E402
from caselens.loaders import OptionalDependencyError  # noqa: E402
from caselens.rag import answer_question  # noqa: E402
from caselens.report import to_markdown  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="CaseLens 案卷/文档审阅（Skill 入口）")
    parser.add_argument("folder", help="材料目录（仅使用虚构或已授权材料）")
    parser.add_argument("--ask", default=None, help="基于材料提问，输出带出处的回答")
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"找不到目录：{folder}", file=sys.stderr)
        raise SystemExit(1)
    try:
        if args.ask:
            from caselens.analyzer import load_documents
            answer = answer_question(args.ask, load_documents(folder))
            print(f"问题：{answer['question']}\n")
            print(answer["answer"])
            print("\n出处：" + ("、".join(c["source"] for c in answer["citations"]) or "无"))
        else:
            print(to_markdown(analyze_folder(folder)))
    except OptionalDependencyError as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
