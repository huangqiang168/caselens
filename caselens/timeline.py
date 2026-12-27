"""案件时间轴生成：把含日期的句子按时间先后排列。"""

from __future__ import annotations

from .extractor import DATE_FULL_RE, Document, extract_entities, split_sentences


# 相对日期的粗略推算天数（仅用于排序展示，不作为证据认定）
RELATIVE_OFFSET = {"当日": 0, "次日": 1, "第二天": 1, "三天后": 3, "一周后": 7}


def build_timeline(documents: list[Document]) -> list[dict]:
    """遍历所有材料，抽出含日期的事件并按日期排序。"""
    events: list[dict] = []
    for doc in documents:
        for sentence in split_sentences(doc.text):
            full_dates = [
                f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
                for y, m, d in DATE_FULL_RE.findall(sentence)
            ]
            if not full_dates:
                continue
            entities = extract_entities(sentence)
            primary_date = full_dates[0]
            events.append(
                {
                    "date": primary_date,
                    "all_dates": full_dates,
                    "source": doc.name,
                    "text": sentence[:180],
                    "persons": [e["name"] for e in entities["persons"]],
                    "organizations": [e["name"] for e in entities["organizations"]],
                    "amounts": [a["text"] for a in entities["amounts"]],
                }
            )

    events.sort(key=lambda e: (e["date"], e["source"]))
    for index, event in enumerate(events, start=1):
        event["index"] = index
    return events
