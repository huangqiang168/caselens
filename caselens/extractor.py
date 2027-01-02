"""要素抽取与敏感信息脱敏。

设计原则：只使用 Python 标准库，规则透明可解释，不上传任何文本。
所有正则说明均使用中文注释，方便 Python 新手阅读和修改。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

from .config import load_rules


# ---------- 敏感信息模式（识别后自动脱敏，不写入报告原文） ----------
ID_CARD_RE = re.compile(r"(?<!\d)(\d{17}[\dXx]|\d{15})(?!\d)")
PHONE_RE = re.compile(r"(?<!\d)(1[3-9]\d{9})(?!\d)")
BANK_CARD_RE = re.compile(r"(?<!\d)([1-9]\d{15,18})(?!\d)")

# ---------- 日期模式 ----------
DATE_FULL_RE = re.compile(r"(\d{4})\s*[年\-/.]\s*(\d{1,2})\s*[月\-/.]\s*(\d{1,2})\s*日?")
DATE_MONTH_RE = re.compile(r"(\d{4})\s*[年\-/.]\s*(\d{1,2})\s*月?(?!\s*\d{1,2}\s*日)")
RELATIVE_DAY_RE = re.compile(r"(当日|次日|第二天|三天后|一周后)")

# ---------- 金额模式 ----------
AMOUNT_RE = re.compile(r"(?:人民币|RMB|￥|¥)?\s*(\d+(?:[,.]\d+)?)\s*(亿元|万元|万|元)")

# ---------- 实体模式 ----------
ROLE_PERSON_RE = re.compile(
    r"(?:报案人|被询问人|询问人|证人|当事人|甲方|乙方|丙方|经办人|法定代表人|"
    r"联系人|收款人|付款人|代理人|负责人|嫌疑人|被害人|申请人|被申请人|委托人)"
    r"[：:]\s*([一-龥]{2,4}|[一-龥]{1,2}某)"
)
# 脱敏姓名（如 张某、李某、王某），这是公开示例中最合规的写法
ANON_PERSON_RE = re.compile(r"([一-龥]{1,2}某|某[一-龥]{1,2})")
ORG_RE = re.compile(
    r"([一-龥A-Za-z0-9（）()·]{2,24}?"
    r"(?:有限责任公司|股份有限公司|有限公司|律师事务所|事务所|分公司|公司|"
    r"派出所|分局|公安局|检察院|法院|银行|支行|集团|中心|协会|研究院|园区))"
)
LOCATION_RE = re.compile(
    r"([一-龥]{2,12}(?:省|市|区|县|镇|街道|路|大道|大厦|广场|小区|园区|码头|车站))"
)
SUB_LOCATION_RE = re.compile(
    r"([一-龥]{2,6}?(?:省|市|区|县|镇|街道|路|大道|大厦|广场|小区|园区|码头|车站))"
)

# 过滤误识别的常用字（如「人张某」「人民币」）
PERSON_LEAD_STRIP = set("人证员长务方甲乙丙经办联系收款付款见证询问报案当事代理负责")
PERSON_STOP_CHARS = set("人民币份该本其上下中的和与在为是有无不认可等款司材料凭证明细账户")
ORG_SPLIT_RE = re.compile(r"(?:通过|经由|来自|实际|流水|转账|付款|收款|请以|并|向|由|在|与|和|为|经|至|到|以|请|见|对|将|把|从|其|该|本|等)")
GENERIC_ORGS = {"银行", "支行", "公司", "分局", "中心", "协会", "法院", "派出所", "研究院", "园区"}
# 地名前常见的动词/量词，用于裁掉误并入的句首文字
LOCATION_SPLIT_CHARS = set("在到至与和为的人确认交货签订付款转账收款联系见证参加提供登记建议核对发现再次向由从被给将其该本等地点为，。；：、 ")

# ---------- 案由/主题标签词典 ----------
TOPIC_KEYWORDS = {
    "合同纠纷": ["合同", "违约", "价款", "服务费", "交货", "解除"],
    "资金往来": ["转账", "付款", "收款", "汇款", "账户", "流水", "凭证"],
    "诈骗线索": ["诈骗", "诱导", "虚假", "冒充", "刷单", "冒充客服"],
    "借贷纠纷": ["借款", "欠条", "利息", "还款", "借贷"],
    "人身损害": ["受伤", "殴打", "伤害", "医院", "验伤"],
    "物品遗失": ["遗失", "丢失", "被盗", "盗窃", "失窃"],
    "公司治理": ["股权", "股东", "决议", "章程", "分红"],
}
SENSITIVE_KEYWORDS = ["身份证", "银行卡", "手机号", "住址", "密码", "验证码"]

UNIT_MULTIPLIER = {"元": 1.0, "万": 10000.0, "万元": 10000.0, "亿元": 100000000.0}


@dataclass
class Document:
    """一份被审阅的材料。"""

    name: str
    text: str
    case_id: str = ""


@dataclass
class AnalysisResult:
    """一份案卷/文档集合的完整审阅结果。"""

    case_id: str
    case_title: str
    documents: list[dict] = field(default_factory=list)
    persons: list[dict] = field(default_factory=list)
    organizations: list[dict] = field(default_factory=list)
    locations: list[dict] = field(default_factory=list)
    amounts: list[dict] = field(default_factory=list)
    dates: list[dict] = field(default_factory=list)
    topics: list[dict] = field(default_factory=list)
    timeline: list[dict] = field(default_factory=list)
    graph: dict = field(default_factory=dict)
    kg: dict = field(default_factory=dict)
    issues: list[dict] = field(default_factory=list)
    redactions: list[dict] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    summary: str = ""

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "case_title": self.case_title,
            "documents": self.documents,
            "persons": self.persons,
            "organizations": self.organizations,
            "locations": self.locations,
            "amounts": self.amounts,
            "dates": self.dates,
            "topics": self.topics,
            "timeline": self.timeline,
            "graph": self.graph,
            "kg": self.kg,
            "issues": self.issues,
            "redactions": self.redactions,
            "stats": self.stats,
            "summary": self.summary,
        }


def mask_sensitive(text: str) -> tuple[str, list[dict]]:
    """把身份证号、手机号、银行卡号替换为脱敏形式，返回新文本与脱敏记录。"""
    records: list[dict] = []

    def replace(match: re.Match, kind: str, mask_fn) -> str:
        raw = match.group(1)
        masked = mask_fn(raw)
        records.append({"type": kind, "masked": masked, "length": len(raw)})
        return masked

    def mask_id(raw: str) -> str:
        return raw[:3] + "*" * (len(raw) - 7) + raw[-4:]

    def mask_phone(raw: str) -> str:
        return raw[:3] + "****" + raw[-4:]

    def mask_card(raw: str) -> str:
        return raw[:4] + " " + "*" * (len(raw) - 8) + " " + raw[-4:]

    text = ID_CARD_RE.sub(lambda m: replace(m, "身份证号", mask_id), text)
    text = BANK_CARD_RE.sub(lambda m: replace(m, "银行卡号", mask_card), text)
    text = PHONE_RE.sub(lambda m: replace(m, "手机号", mask_phone), text)
    return text, records


def _count_items(items: Iterable[str]) -> list[dict]:
    """统计每个实体出现的次数，按频次降序排列。"""
    counter: dict[str, int] = {}
    for item in items:
        key = item.strip()
        if key:
            counter[key] = counter.get(key, 0) + 1
    return [{"name": k, "count": v} for k, v in sorted(counter.items(), key=lambda x: (-x[1], x[0]))]


def parse_amount(number: str, unit: str) -> float:
    """把 '12.5 万元' 统一换算成以元为单位的数字。"""
    return round(float(number.replace(",", "")) * UNIT_MULTIPLIER[unit], 2)


def format_amount(value: float) -> str:
    """把以元为单位的金额格式化成易读中文字符串。"""
    if value >= 100000000:
        return f"{value / 100000000:.4g}亿元"
    if value >= 10000:
        return f"{value / 10000:.4g}万元"
    return f"{value:.2f}元"


def _clean_person(name: str) -> str:
    """裁掉误并入的角色后缀字，如「人张某」→「张某」。"""
    while name and name[0] in PERSON_LEAD_STRIP:
        name = name[1:]
    if not (2 <= len(name) <= 4) or (set(name) & PERSON_STOP_CHARS):
        return ""
    return name


def _clean_org(name: str) -> str:
    """裁掉机构名前面的动词/介词片段，并排除泛称。"""
    pieces = ORG_SPLIT_RE.split(name)
    name = pieces[-1] if pieces else name
    return "" if name in GENERIC_ORGS or len(name) < 4 else name


def _clean_locations(text: str) -> list[str]:
    """从匹配片段中裁掉句首文字，再拆出省/市/区/大厦等地点单元。"""
    found: list[str] = []
    for raw in LOCATION_RE.findall(text):
        piece = ""
        for char in raw:
            if char in LOCATION_SPLIT_CHARS:
                piece = ""
            else:
                piece += char
        found.extend(SUB_LOCATION_RE.findall(piece))
    return found


def extract_entities(text: str) -> dict:
    """从一段文本中抽取人物、机构、地点、金额、日期与主题标签。"""
    organizations = [o for o in (_clean_org(x) for x in ORG_RE.findall(text)) if o]
    org_blob = " ".join(organizations)
    persons = [
        cleaned
        for n in ROLE_PERSON_RE.findall(text) + ANON_PERSON_RE.findall(text)
        for cleaned in [_clean_person(n)]
        if cleaned and cleaned not in org_blob
    ]
    locations = _clean_locations(text)

    amounts: list[dict] = []
    for number, unit in AMOUNT_RE.findall(text):
        amounts.append({"text": f"{number}{unit}", "value": parse_amount(number, unit)})

    dates: list[str] = []
    for year, month, day in DATE_FULL_RE.findall(text):
        dates.append(f"{int(year):04d}-{int(month):02d}-{int(day):02d}")
    for year, month in DATE_MONTH_RE.findall(text):
        dates.append(f"{int(year):04d}-{int(month):02d}")
    for word in RELATIVE_DAY_RE.findall(text):
        dates.append(word)

    topics = [name for name, words in load_rules()["topics"].items() if any(w in text for w in words)]

    return {
        "persons": _count_items(persons),
        "organizations": _count_items(organizations),
        "locations": _count_items(locations),
        "amounts": amounts,
        "dates": dates,
        "topics": topics,
    }


def split_sentences(text: str) -> list[str]:
    """按中文标点把文本切成句子，便于逐句定位时间轴与关系共现。"""
    parts = re.split(r"(?<=[。！？；\n])", text)
    return [p.strip() for p in parts if p and p.strip()]
