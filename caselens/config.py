"""自定义规则与词表配置（零依赖 JSON，默认行为与内置规则一致）。

加载优先级：
    1. 环境变量 CASEENS_RULES 指向的 JSON 文件
    2. 包内 caselens/rules.json（作为可直接复制修改的模板）
    3. 本文件 DEFAULT_RULES 内置默认值

只需在自定义 JSON 中写想覆盖的字段，其余字段自动沿用默认值。
例：CASEENS_RULES=my_rules.json python app.py --cli
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

ENV_NAME = "CASEENS_RULES"
BUNDLED_RULES = Path(__file__).resolve().parent / "rules.json"

DEFAULT_RULES: dict[str, Any] = {
    # 金额一致性检查关注的事项名称
    "amount_labels": ["合同总额", "总价款", "服务费", "借款金额", "转账金额", "付款金额", "保证金"],
    # 时序检查的事件关键词
    "date_event_keywords": {
        "签约": ["签订", "签约", "订立合同", "签署"],
        "付款": ["付款", "转账", "汇款", "支付"],
        "案发": ["案发", "事发", "发现被骗", "发生争议"],
        "报案": ["报案", "报警", "立案"],
    },
    # 案由/主题标签词典
    "topics": {
        "合同纠纷": ["合同", "违约", "价款", "服务费", "交货", "解除"],
        "资金往来": ["转账", "付款", "收款", "汇款", "账户", "流水", "凭证"],
        "诈骗线索": ["诈骗", "诱导", "虚假", "冒充", "刷单", "冒充客服"],
        "借贷纠纷": ["借款", "欠条", "利息", "还款", "借贷"],
        "人身损害": ["受伤", "殴打", "伤害", "医院", "验伤"],
        "物品遗失": ["遗失", "丢失", "被盗", "盗窃", "失窃"],
        "公司治理": ["股权", "股东", "决议", "章程", "分红"],
    },
    # 累计出现达到该次数的主体标记为「高频主体」
    "high_frequency_threshold": 3,
}


def rules_source() -> str:
    """返回当前规则来源说明，便于排查配置是否生效。"""
    custom = os.environ.get(ENV_NAME, "").strip()
    if custom:
        return f"自定义文件：{custom}"
    if BUNDLED_RULES.is_file():
        return f"内置模板：{BUNDLED_RULES}"
    return "内置默认规则"


@lru_cache(maxsize=8)
def _load_json_cached(path_str: str) -> dict[str, Any]:
    path = Path(path_str)
    if not path.is_file():
        raise FileNotFoundError(f"找不到规则文件：{path}（请检查 {ENV_NAME} 环境变量）")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"规则文件不是合法 JSON：{path}（{exc}）") from exc
    if not isinstance(data, dict):
        raise ValueError(f"规则文件顶层必须是 JSON 对象：{path}")
    return data


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """字典字段逐键合并，列表与其他类型整体替换。"""
    merged = {k: (v.copy() if isinstance(v, (dict, list)) else v) for k, v in base.items()}
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


def load_rules(path: str | Path | None = None) -> dict[str, Any]:
    """返回合并后的规则字典；结果按文件路径缓存，避免逐句读取磁盘。"""
    if path is not None:
        return _merge(DEFAULT_RULES, _load_json_cached(str(Path(path).resolve())))
    custom = os.environ.get(ENV_NAME, "").strip()
    if custom:
        return _merge(DEFAULT_RULES, _load_json_cached(str(Path(custom).resolve())))
    if BUNDLED_RULES.is_file():
        return _merge(DEFAULT_RULES, _load_json_cached(str(BUNDLED_RULES)))
    return {k: (v.copy() if isinstance(v, (dict, list)) else v) for k, v in DEFAULT_RULES.items()}


def clear_cache() -> None:
    """清空规则缓存（供测试或热重载使用）。"""
    _load_json_cached.cache_clear()
