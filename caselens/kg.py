"""语义化知识图谱：按类型识别实体，按语义动词抽取带标签的关系，并保留原文依据。

实体类型：date（时间）、person（人物）、org（公司/机构）、location（城市/地点）、amount（费用/金额）。
关系示例：签约、付款、合同总额、经办人、联系人、到访、交货、发生地。
与 graph.py 的「同句共现」图并存，kg 字段用于更精确的可视化与核查。
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict

from .extractor import (
    AMOUNT_RE,
    DATE_FULL_RE,
    Document,
    extract_entities,
    format_amount,
    split_sentences,
)

KIND_LABEL = {
    "date": "时间",
    "person": "人物",
    "org": "公司/机构",
    "location": "城市/地点",
    "amount": "费用/金额",
}

ROLE_RE = re.compile(
    r"(甲方联系人|乙方联系人|经办人|法定代表人|联系人|收款人|付款人|代理人|负责人|报案人|被询问人|证人)"
)
AMOUNT_LABEL_RE = re.compile(
    r"(合同总额|总价款|服务费|转账金额|付款金额|借款金额|保证金|首期款|尾款|本金|佣金)"
)
SIGN_RE = re.compile(r"(签订|签约|订立|签署)")
PAY_RE = re.compile(r"(付款|转账|汇款|支付)(?!人|方)")
# 「交货地点为…」只是描述地点，不算交货动作；要求后面接具体货物才算
DELIVER_RE = re.compile(
    r"(交付|交货)(?:了)?(?:首批|第二批|全部|设备|货物|产品|物资|完成)|(?:完成|已)(?:交付|交货)"
)
CONFIRM_RE = re.compile(r"(确认|验收|核对|认可|无异议)")
REPORT_RE = re.compile(r"(报案|报警|举报)")
VISIT_RE = re.compile(r"(到访|参加|出差|前往|抵达)")
DELIVER_LOC_RE = re.compile(r"(?:交货地点|交付地点|送货地址|交货至)\s*(?:为|是|：|:|在)?\s*(.+)")


def _location_relation(sentence: str, loc: str) -> str:
    """判断某个地点在句子里的角色：交货至 / 到访 / 涉及地点。"""
    m = DELIVER_LOC_RE.search(sentence)
    if m and loc in m.group(1):
        return "交货至"
    if VISIT_RE.search(sentence) and re.search(r"(?:在|到|至)" + re.escape(loc), sentence):
        return "到访"
    return "涉及地点"


def _node_id(kind: str, label: str) -> str:
    return f"{kind}:{label}"


def _amount_label(sentence: str, amount_text: str) -> str:
    pos = sentence.find(amount_text)
    if pos < 0:
        return "涉及金额"
    window = sentence[max(0, pos - 24):pos]
    matches = AMOUNT_LABEL_RE.findall(window)
    return matches[-1] if matches else "涉及金额"


def _entity_lists(sentence: str) -> dict[str, list[str]]:
    ent = extract_entities(sentence)
    dates = [f"{int(y):04d}-{int(m):02d}-{int(d):02d}" for y, m, d in DATE_FULL_RE.findall(sentence)]
    amounts = [f"{num}{unit}" for num, unit in AMOUNT_RE.findall(sentence)]
    return {
        "date": list(dict.fromkeys(dates)),
        "person": list(dict.fromkeys(p["name"] for p in ent["persons"])),
        "org": list(dict.fromkeys(o["name"] for o in ent["organizations"])),
        "location": list(dict.fromkeys(l["name"] for l in ent["locations"])),
        "amount": list(dict.fromkeys(amounts)),
    }


def _add_edge(edges: dict, a: str, b: str, relation: str, source: str, text: str) -> None:
    if a == b:
        return
    key = (a, b, relation)
    edge = edges.setdefault(key, {"source": a, "target": b, "relation": relation,
                                  "weight": 0, "evidence": []})
    edge["weight"] += 1
    snippet = f"[{source}] {text[:140]}"
    if snippet not in edge["evidence"] and len(edge["evidence"]) < 3:
        edge["evidence"].append(snippet)


def build_kg(documents: list[Document], max_edges: int = 120) -> dict:
    """从已脱敏的材料中构建语义图谱。"""
    nodes: dict[str, dict] = {}
    edges: dict[tuple[str, str, str], dict] = {}

    def touch(kind: str, label: str, source: str) -> str:
        nid = _node_id(kind, label)
        node = nodes.setdefault(nid, {"id": nid, "label": label, "kind": kind,
                                      "kind_label": KIND_LABEL[kind], "count": 0, "sources": []})
        node["count"] += 1
        if source not in node["sources"]:
            node["sources"].append(source)
        return nid

    for doc in documents:
        for sentence in split_sentences(doc.text):
            if sentence.startswith("【") or sentence.startswith("材料名称"):
                continue
            ent = _entity_lists(sentence)
            if not any(ent.values()):
                continue
            ids = {k: [touch(k, v, doc.name) for v in vals] for k, vals in ent.items()}

            # 1. 时间 → 主体/地点/金额：根据句中动作打标签
            action = "发生"
            if SIGN_RE.search(sentence):
                action = "签约"
            elif PAY_RE.search(sentence):
                action = "付款"
            elif CONFIRM_RE.search(sentence) and DELIVER_RE.search(sentence):
                action = "确认"
            elif DELIVER_RE.search(sentence):
                action = "交货"
            elif REPORT_RE.search(sentence):
                action = "报案"
            for d in ids["date"]:
                for p in ids["person"]:
                    _add_edge(edges, d, p, action, doc.name, sentence)
                for o in ids["org"]:
                    _add_edge(edges, d, o, action, doc.name, sentence)
                for loc_id, loc in zip(ids["location"], ent["location"]):
                    rel = _location_relation(sentence, loc)
                    if rel == "涉及地点" and action != "发生":
                        rel = "发生地"
                    _add_edge(edges, d, loc_id, rel, doc.name, sentence)
                for a_id, amt in zip(ids["amount"], ent["amount"]):
                    amt_label = _amount_label(sentence, amt)
                    rel = amt_label if amt_label != "涉及金额" else (action if action != "发生" else "涉及金额")
                    _add_edge(edges, d, a_id, rel, doc.name, sentence)

            # 2. 人物 ↔ 公司：角色关系（经办人/联系人/收款人…）
            roles = ROLE_RE.findall(sentence)
            role = roles[0] if roles else "关联"
            for p in ids["person"]:
                for o in ids["org"]:
                    _add_edge(edges, p, o, role, doc.name, sentence)

            # 3. 主体 → 地点：逐个地点判断角色，避免把参会城市误标成交货地点
            for loc_id, loc in zip(ids["location"], ent["location"]):
                rel = _location_relation(sentence, loc)
                for p in ids["person"]:
                    _add_edge(edges, p, loc_id, rel, doc.name, sentence)
                for o in ids["org"]:
                    _add_edge(edges, o, loc_id, rel, doc.name, sentence)

            # 4. 主体 → 金额：优先用「合同总额 / 服务费」等原文标签
            for amt, a in zip(ent["amount"], ids["amount"]):
                rel = _amount_label(sentence, amt)
                if rel == "涉及金额" and PAY_RE.search(sentence):
                    rel = "付款"
                for p in ids["person"]:
                    _add_edge(edges, p, a, rel, doc.name, sentence)
                for o in ids["org"]:
                    _add_edge(edges, o, a, rel, doc.name, sentence)

            # 5. 金额 ↔ 金额：汇总/合计关系（如「转账金额合计35万元」）
            if len(ids["amount"]) > 1 and ("合计" in sentence or "共计" in sentence):
                for a, b in zip(ids["amount"], ids["amount"][1:]):
                    _add_edge(edges, a, b, "合计", doc.name, sentence)

    edge_list = sorted(edges.values(), key=lambda e: (-e["weight"], e["relation"]))[:max_edges]
    used = {e["source"] for e in edge_list} | {e["target"] for e in edge_list}
    node_list = [nodes[nid] for nid in sorted(used)]
    relation_counts = dict(Counter(e["relation"] for e in edge_list).most_common())
    return {
        "nodes": node_list,
        "edges": edge_list,
        "kind_labels": KIND_LABEL,
        "relation_counts": relation_counts,
        "stats": {
            "nodes": len(node_list),
            "edges": len(edge_list),
            "by_kind": dict(Counter(n["kind"] for n in node_list)),
        },
    }
