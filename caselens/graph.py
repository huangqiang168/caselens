"""关系图谱数据构建：基于同一句中的实体共现生成可交互图谱。"""

from __future__ import annotations

from .extractor import Document, extract_entities, split_sentences


def _entity_kind(name: str, persons: set[str], orgs: set[str], locs: set[str]) -> str:
    if name in persons:
        return "person"
    if name in orgs:
        return "org"
    if name in locs:
        return "location"
    return "other"


def build_graph(persons: list[dict], organizations: list[dict],
                locations: list[dict], documents: list[Document]) -> dict:
    """统计实体在同一句话中的共现次数，输出节点与边。"""
    person_names = {p["name"] for p in persons}
    org_names = {o["name"] for o in organizations}
    loc_names = {l["name"] for l in locations}

    node_meta: dict[str, dict] = {}
    for name in person_names:
        node_meta[name] = {"id": name, "label": name, "kind": "person"}
    for name in org_names:
        node_meta[name] = {"id": name, "label": name, "kind": "org"}
    for name in loc_names:
        node_meta[name] = {"id": name, "label": name, "kind": "location"}

    edge_counter: dict[tuple[str, str], int] = {}
    for doc in documents:
        for sentence in split_sentences(doc.text):
            entities = extract_entities(sentence)
            names = list(dict.fromkeys(
                [e["name"] for e in entities["persons"]]
                + [e["name"] for e in entities["organizations"]]
                + [e["name"] for e in entities["locations"]]
            ))
            # 一句话里的实体两两连线；限制单句实体数避免图过密
            if len(names) > 8:
                names = names[:8]
            for i in range(len(names)):
                for j in range(i + 1, len(names)):
                    a, b = sorted((names[i], names[j]))
                    edge_counter[(a, b)] = edge_counter.get((a, b), 0) + 1

    used = set()
    edges = []
    for (a, b), weight in sorted(edge_counter.items(), key=lambda x: -x[1]):
        used.add(a)
        used.add(b)
        edges.append({"source": a, "target": b, "weight": weight})

    nodes = [node_meta[name] for name in sorted(used)]
    return {"nodes": nodes, "edges": edges}
