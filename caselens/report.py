"""把审阅结果导出为 Markdown 报告或 JSON 结构化数据。"""

from __future__ import annotations

import json
from .extractor import AnalysisResult, format_amount

LEVEL_LABEL = {"high": "高优先级", "medium": "中优先级", "info": "提示"}


def to_markdown(result: AnalysisResult) -> str:
    """生成一份可直接交给人工复核的 Markdown 审阅报告（仅含脱敏文本）。"""
    lines: list[str] = [
        f"# {result.case_title} · 智能审阅报告",
        "",
        "> 本报告由 CaseLens 本地生成，仅基于虚构或已授权材料做规则提示，",
        "> 不构成事实认定、执法建议或法律意见。所有敏感信息已自动脱敏。",
        "",
        "## 一、概览",
        "",
        result.summary,
        "",
        "| 指标 | 数值 |",
        "| --- | ---: |",
        f"| 材料份数 | {result.stats['documents']} |",
        f"| 时间节点 | {result.stats['events']} |",
        f"| 人物 / 机构 | {result.stats['persons']} / {result.stats['organizations']} |",
        f"| 金额记录 | {result.stats['amounts']} |",
        f"| 高 / 中优先级疑点 | {result.stats['high_issues']} / {result.stats['medium_issues']} |",
        f"| 自动脱敏 | {result.stats['redactions']} 处 |",
        "",
        "## 二、疑点与待复核事项",
        "",
    ]
    if not result.issues:
        lines.append("未触发规则提示。")
    for idx, issue in enumerate(result.issues, start=1):
        lines.append(f"### {idx}. [{LEVEL_LABEL.get(issue['level'], '提示')}] {issue['title']}")
        lines.append("")
        lines.append(issue["detail"])
        for evidence in issue["evidence"]:
            lines.append(f"- 依据：{evidence}")
        lines.append("")

    lines.extend(["## 三、案件时间轴", ""])
    if not result.timeline:
        lines.append("未识别到含明确日期的事件。")
    for event in result.timeline:
        lines.append(f"- **{event['date']}** [{event['source']}] {event['text']}")
    lines.append("")

    lines.extend(["## 四、要素清单", ""])
    lines.append("### 人物")
    lines.append("、".join(f"{p['name']}({p['count']})" for p in result.persons) or "无")
    lines.append("")
    lines.append("### 机构")
    lines.append("、".join(f"{o['name']}({o['count']})" for o in result.organizations) or "无")
    lines.append("")
    lines.append("### 地点")
    lines.append("、".join(f"{l['name']}({l['count']})" for l in result.locations) or "无")
    lines.append("")
    lines.append("### 金额")
    lines.append(
        "、".join(f"{a['text']}（约 {format_amount(a['value'])}）" for a in result.amounts) or "无"
    )
    lines.append("")
    lines.append("### 主题标签")
    lines.append("、".join(result.topics) or "无")
    lines.append("")

    lines.extend(["## 五、语义关系清单（前 30 条）", ""])
    kg = result.kg or {}
    lines.append(
        f"实体 {kg.get('stats', {}).get('nodes', 0)} 个、关系 {kg.get('stats', {}).get('edges', 0)} 条；"
        f"关系类型：{'、'.join(kg.get('relation_counts', {})) or '无'}。"
    )
    lines.append("")
    for edge in kg.get("edges", [])[:30]:
        source = edge["source"].split(":", 1)[-1]
        target = edge["target"].split(":", 1)[-1]
        evidence = (edge.get("evidence") or [""])[0]
        lines.append(f"- {source} —[{edge['relation']}]→ {target}；依据：{evidence}")
    if not kg.get("edges"):
        lines.append("未抽取到语义关系。")
    lines.append("")
    lines.append("> 关系由规则从脱敏文本抽取，需人工复核原文；不代表事实认定。")
    lines.append("")

    lines.extend(["## 六、材料清单", ""])
    for doc in result.documents:
        lines.append(f"- {doc['name']}（{doc['chars']} 字，脱敏 {doc['redactions']} 处）")
    lines.append("")
    lines.append("---")
    lines.append("*CaseLens · 本地离线运行，数据不出本机*")
    return "\n".join(lines)


def to_json(result: AnalysisResult, indent: int = 2) -> str:
    """导出结构化 JSON，便于接入其他系统或做二次分析。"""
    return json.dumps(result.to_dict(), ensure_ascii=False, indent=indent)
