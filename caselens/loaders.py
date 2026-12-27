"""文档读取器：文本直接读，docx 用标准库解析，pdf 按需使用 pypdf。

设计目标：核心始终保持零第三方依赖；PDF 属于可选增强，
未安装 pypdf 时给出清晰的安装提示，而不是抛出一堆 traceback。
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

PLAIN_SUFFIXES = {".txt", ".md", ".csv", ".json"}
DOCX_SUFFIX = ".docx"
PDF_SUFFIX = ".pdf"
SUPPORTED_SUFFIXES = PLAIN_SUFFIXES | {DOCX_SUFFIX, PDF_SUFFIX}

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MAX_FILE_BYTES = 20 * 1024 * 1024  # 单份材料上限 20 MB


class OptionalDependencyError(RuntimeError):
    """可选依赖未安装时抛出的友好错误。"""


def read_docx_bytes(data: bytes) -> str:
    """用 Python 标准库解析 .docx（本质是 zip 包里的 document.xml），无需安装任何库。"""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            xml_bytes = archive.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError) as exc:
        raise ValueError("无法解析 .docx：文件可能损坏或不是有效的 Word 文档") from exc

    root = ET.fromstring(xml_bytes)
    lines: list[str] = []
    tag_p = f"{{{W_NS}}}p"
    tag_t = f"{{{W_NS}}}t"
    tag_tab = f"{{{W_NS}}}tab"
    tag_br = f"{{{W_NS}}}br"

    # 遍历所有段落（含表格单元格内的段落），按文档原有顺序拼接
    for paragraph in root.iter(tag_p):
        parts: list[str] = []
        for node in paragraph.iter():
            if node.tag == tag_t and node.text:
                parts.append(node.text)
            elif node.tag == tag_tab:
                parts.append("\t")
            elif node.tag == tag_br:
                parts.append("\n")
        line = "".join(parts).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def read_pdf_bytes(data: bytes) -> str:
    """读取 .pdf 文本层；需要可选依赖 pypdf。扫描版 PDF 需先做 OCR。"""
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        try:
            from PyPDF2 import PdfReader  # type: ignore
        except ImportError as exc:
            raise OptionalDependencyError(
                "读取 PDF 需要额外安装 pypdf：在终端运行 pip install pypdf "
                "（.docx / .txt / .md / .csv / .json 无需安装即可使用）"
            ) from exc

    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001
        raise ValueError("无法解析 .pdf：文件可能损坏或受密码保护") from exc

    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception as exc:  # noqa: BLE001
            raise ValueError("该 PDF 已加密，请先解除密码后再导入") from exc

    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text.strip())
    result = "\n".join(pages)
    if not result.strip():
        raise ValueError(
            "该 PDF 没有可提取的文字层（可能是扫描件/图片），请先做 OCR 转成文字再导入"
        )
    return result


def read_bytes_as_text(name: str, data: bytes) -> str:
    """按文件扩展名把原始字节转成纯文本，供后续审阅流水线统一处理。"""
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"材料 {name} 超过 20 MB 上限，请拆分后再导入")
    suffix = Path(name).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(
            f"不支持的文件格式 {suffix or '(无扩展名)'}；"
            f"支持：{', '.join(sorted(SUPPORTED_SUFFIXES))}"
        )
    if suffix == DOCX_SUFFIX:
        return read_docx_bytes(data)
    if suffix == PDF_SUFFIX:
        return read_pdf_bytes(data)
    return data.decode("utf-8-sig", errors="replace")


def read_document(path: str | Path) -> str:
    """读取磁盘上的一个材料文件。"""
    path = Path(path)
    return read_bytes_as_text(path.name, path.read_bytes())


def safe_filename(name: str) -> str:
    """只保留文件名本身，防止路径穿越。"""
    cleaned = re.split(r"[\\/]", str(name))[-1].strip()
    return cleaned[:120] or "未命名材料.txt"
