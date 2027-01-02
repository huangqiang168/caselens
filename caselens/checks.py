"""疑点与矛盾检查：用可解释的规则提示需要人工复核的地方。

注意：这些只是"提示"，不是结论，更不能替代办案或法务人员的判断。
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from .config import load_rules
from .extractor import (
    AMOUNT_RE,
    DATE_FULL_RE,
    Document,
    extract_entities,
    format_amount,
    split_sentences,
)

AMOUNT_LABELS = ["合同总额", "总价款", "服务费", "借款金额", "转账金额", "付款金额", "保证金"]
DATE_EVENT_KEYWORDS = {
    "签约": ["签订", "签约", "订立合同", "签署"],
    "付款": ["付款", "转账", "汇款", "支付"],
    "案发": ["案发", "事发", "发现被骗", "发生争议"],
    "报案": ["报案", "报警", "立案"],
}


def _issue(level: str, title: str, detail: str, evidence: list[str] | None = None) -> dict:
    return {"level": level, "title": title, "detail": detail, "evidence": evidence or []}


def check_amount_consistency(documents: list[Document]) -> list[dict]:
    """同一事项（如合同总额）在不同材料中出现不同金额时提示复核。"""
    by_label: dict[str, set[float]] = defaultdict(set)
    snippets: dict[str, list[str]] = defaultdict(list)
    for doc in documents:
        for sentence in split_sentences(doc.text):
            for label in load_rules()["amount_labels"]:
                pos = sentence.find(label)
                if pos < 0:
                    continue
                # 只取紧跟在该事项词后面的第一个金额，避免把同句其他金额算进来
                window = sentence[pos:pos + 30]
                match = AMOUNT_RE.search(window)
                if not match:
                    continue
                from .extractor import parse_amount
                value = parse_amount(match.group(1), match.group(2))
                by_label[label].add(value)
                snippet = f"[{doc.name}] {sentence[:90]}"
                if snippet not in snippets[label]:
                    snippets[label].append(snippet)
    issues = []
    for label, values in by_label.items():
        if len(values) > 1:
            readable = "、".join(format_amount(v) for v in sorted(values))
            issues.append(
                _issue(
                    "high",
                    f"「{label}」金额不一致",
                    f"材料中「{label}」出现多个数值：{readable}，建议核对原始凭证。",
                    snippets[label][:3],
                )
            )
    return issues


def check_location_conflicts(documents: list[Document]) -> list[dict]:
    """同一人在同一天出现在不同城市时提示复核。"""
    sightings: dict[tuple[str, str], set[str]] = defaultdict(set)
    evidence: dict[tuple[str, str], list[str]] = defaultdict(list)
    for doc in documents:
        for sentence in split_sentences(doc.text):
            dates = [f"{int(y):04d}-{int(m):02d}-{int(d):02d}" for y, m, d in DATE_FULL_RE.findall(sentence)]
            if not dates:
                continue
            entities = extract_entities(sentence)
            cities = {loc["name"] for loc in entities["locations"] if "市" in loc["name"]}
            if not cities:
                continue
            for person in entities["persons"]:
                key = (person["name"], dates[0])
                sightings[key].update(cities)
                evidence[key].append(f"[{doc.name}] {sentence[:90]}")
    issues = []
    for (person, day), cities in sightings.items():
        if len(cities) > 1:
            issues.append(
                _issue(
                    "high",
                    f"{person} 在 {day} 出现跨城市记录",
                    f"同一天出现于 {'、'.join(sorted(cities))}，可能是行程记录矛盾，也可能是转述误差。",
                    evidence[(person, day)][:3],
                )
            )
    return issues


def check_time_order(documents: list[Document]) -> list[dict]:
    """检查签约/付款、案发/报案等常见先后顺序是否异常。"""
    dates_by_event: dict[str, list[str]] = defaultdict(list)
    for doc in documents:
        for sentence in split_sentences(doc.text):
            found = [
                f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
                for y, m, d in DATE_FULL_RE.findall(sentence)
            ]
            if not found:
                continue
            for event, words in load_rules()["date_event_keywords"].items():
                if any(w in sentence for w in words):
                    dates_by_event[event].append(found[0])

    issues = []
    pairs = [("签约", "付款", "付款早于签约"), ("案发", "报案", "报案早于案发")]
    for earlier, later, title in pairs:
        if dates_by_event[earlier] and dates_by_event[later]:
            if min(dates_by_event[later]) < min(dates_by_event[earlier]):
                issues.append(
                    _issue(
                        "medium",
                        title,
                        f"{later}最早记录为 {min(dates_by_event[later])}，{earlier}最早记录为 "
                        f"{min(dates_by_event[earlier])}，建议核对日期口径。",
                        [f"{earlier}: {', '.join(sorted(set(dates_by_event[earlier])))}",
                         f"{later}: {', '.join(sorted(set(dates_by_event[later])))}"],
                    )
                )
    return issues


def check_missing_elements(documents: list[Document], analysis: dict[str, Any]) -> list[dict]:
    """检查是否缺少日期、金额、当事人等关键要素。"""
    issues = []
    if not analysis["dates"]:
        issues.append(_issue("medium", "缺少明确日期", "所有材料中未识别到具体日期，时间轴无法生成。"))
    if not analysis["persons"]:
        issues.append(_issue("medium", "缺少当事人信息", "未识别到人物角色或姓名，请检查材料格式。"))
    if not analysis["amounts"] and "资金往来" not in analysis["topics"]:
        issues.append(_issue("info", "未识别到金额", "材料中未发现金额表述，如涉及款项请补充凭证说明。"))
    return issues


def check_key_entities(persons: list[dict], organizations: list[dict]) -> list[dict]:
    """列出高频出现的主体，作为重点核查对象。"""
    issues = []
    threshold = int(load_rules()["high_frequency_threshold"])
    for item in persons + organizations:
        if item["count"] >= threshold:
            issues.append(
                _issue(
                    "info",
                    f"高频主体：{item['name']}",
                    f"在多处材料中累计出现 {item['count']} 次，建议优先核对其陈述与关联记录。",
                )
            )
    return issues


def check_redactions(redactions: list[dict]) -> list[dict]:
    """提示已自动脱敏的敏感信息数量。"""
    if not redactions:
        return []
    by_type: dict[str, int] = defaultdict(int)
    for item in redactions:
        by_type[item["type"]] += 1
    detail = "、".join(f"{k} {v} 处" for k, v in by_type.items())
    return [_issue("info", "已自动脱敏敏感信息", f"报告中已隐藏：{detail}，原始文本不会出现在导出结果中。")]


def run_all_checks(documents: list[Document], analysis: dict[str, Any]) -> list[dict]:
    """汇总所有规则检查结果，按严重程度排序。"""
    issues: list[dict] = []
    issues.extend(check_amount_consistency(documents))
    issues.extend(check_location_conflicts(documents))
    issues.extend(check_time_order(documents))
    issues.extend(check_missing_elements(documents, analysis))
    issues.extend(check_key_entities(analysis["persons"], analysis["organizations"]))
    issues.extend(check_redactions(analysis["redactions"]))
    order = {"high": 0, "medium": 1, "info": 2}
    issues.sort(key=lambda item: order.get(item["level"], 9))
    return issues
