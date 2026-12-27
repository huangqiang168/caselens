"""审阅总调度：把读取、脱敏、抽取、时间轴、图谱、规则检查串成一条流水线。"""

from __future__ import annotations

from pathlib import Path

from . import __version__
from .checks import run_all_checks
from .extractor import AnalysisResult, Document, extract_entities, mask_sensitive
from .graph import build_graph
from .kg import build_kg
from .loaders import SUPPORTED_SUFFIXES, read_document
from .timeline import build_timeline


def load_documents(folder: str | Path) -> list[Document]:
    """读取一个案例文件夹下所有受支持的材料（按文件名排序）。"""
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"找不到案卷目录：{folder}")
    docs: list[Document] = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            text = read_document(path)
            docs.append(Document(name=str(path.relative_to(folder)).replace("\\", "/"), text=text))
    return docs


def analyze(documents: list[Document], case_id: str = "untitled", case_title: str = "") -> AnalysisResult:
    """对一组材料执行完整审阅，返回结构化结果。"""
    # 第一步：先脱敏，后续所有抽取与导出都基于脱敏后的文本
    clean_docs: list[Document] = []
    redactions: list[dict] = []
    doc_summaries: list[dict] = []
    for doc in documents:
        clean_text, found = mask_sensitive(doc.text)
        clean_docs.append(Document(name=doc.name, text=clean_text, case_id=case_id))
        for item in found:
            redactions.append({"source": doc.name, **item})
        doc_summaries.append({"name": doc.name, "chars": len(clean_text), "redactions": len(found)})

    # 第二步：汇总各文档的实体与主题
    merged: dict[str, list[dict]] = {
        "persons": [], "organizations": [], "locations": [], "amounts": [], "dates": [], "topics": []
    }
    for doc in clean_docs:
        part = extract_entities(doc.text)
        for key in ("persons", "organizations", "locations"):
            merged[key].extend(part[key])
        merged["amounts"].extend(part["amounts"])
        merged["dates"].extend(part["dates"])
        for topic in part["topics"]:
            if topic not in merged["topics"]:
                merged["topics"].append(topic)

    def merge_counts(items: list[dict]) -> list[dict]:
        counter: dict[str, int] = {}
        for item in items:
            counter[item["name"]] = counter.get(item["name"], 0) + item["count"]
        return [{"name": k, "count": v} for k, v in sorted(counter.items(), key=lambda x: (-x[1], x[0]))]

    result = AnalysisResult(
        case_id=case_id,
        case_title=case_title or case_id,
        documents=doc_summaries,
        persons=merge_counts(merged["persons"]),
        organizations=merge_counts(merged["organizations"]),
        locations=merge_counts(merged["locations"]),
        amounts=merged["amounts"],
        dates=sorted(set(merged["dates"])),
        topics=merged["topics"],
        redactions=redactions,
    )

    # 第三步：时间轴、关系图谱、语义知识图谱、疑点规则
    result.timeline = build_timeline(clean_docs)
    result.graph = build_graph(result.persons, result.organizations, result.locations, clean_docs)
    result.kg = build_kg(clean_docs)
    result.issues = run_all_checks(clean_docs, result.to_dict())

    high = sum(1 for i in result.issues if i["level"] == "high")
    medium = sum(1 for i in result.issues if i["level"] == "medium")
    result.stats = {
        "version": __version__,
        "documents": len(doc_summaries),
        "events": len(result.timeline),
        "persons": len(result.persons),
        "organizations": len(result.organizations),
        "locations": len(result.locations),
        "amounts": len(result.amounts),
        "high_issues": high,
        "medium_issues": medium,
        "redactions": len(redactions),
        "graph_nodes": len(result.graph["nodes"]),
        "graph_edges": len(result.graph["edges"]),
        "kg_nodes": len(result.kg["nodes"]),
        "kg_edges": len(result.kg["edges"]),
        "kg_relations": len(result.kg["relation_counts"]),
    }
    topic_text = "、".join(result.topics) if result.topics else "未分类"
    result.summary = (
        f"共审阅 {len(doc_summaries)} 份材料，识别 {len(result.timeline)} 个时间节点、"
        f"{len(result.persons)} 位人物、{len(result.organizations)} 家机构，"
        f"涉及主题：{topic_text}；提示高优先级疑点 {high} 项、中优先级 {medium} 项，"
        f"已自动脱敏 {len(redactions)} 处敏感信息。"
    )
    return result


def analyze_folder(folder: str | Path, case_id: str | None = None, case_title: str = "") -> AnalysisResult:
    """读取目录并审阅，是命令行与网页共用的入口。"""
    folder = Path(folder)
    return analyze(load_documents(folder), case_id=case_id or folder.name, case_title=case_title)
