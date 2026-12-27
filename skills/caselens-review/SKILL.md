---
name: caselens-review
description_zh: 使用 CaseLens 对案卷、合同、笔录、公文做本地脱敏审阅与问答，输出时间轴、要素清单、语义知识图谱与疑点提示
description_en: Review case files, contracts, notes and documents locally with masking, timeline, entity graph and consistency checks
description: 当用户需要审阅案卷/合同/笔录/公文、核对时间轴与金额、整理要素清单、查找前后矛盾，或基于材料做带出处的问答时使用。仅处理虚构或已授权材料。
---

# CaseLens 案卷/文档审阅技能

本技能封装 [CaseLens](https://github.com/huangqiang168/caselens) 的本地离线审阅能力。
**核心零依赖、不联网、不落盘，敏感信息自动脱敏。**

## 何时使用

- 用户上传或指定一批合同、笔录、会议纪要、凭证说明，要求整理时间轴、人物/机构/金额要素；
- 用户要求检查材料中的前后矛盾（金额不一致、同日跨城市、时序异常等）；
- 用户要求基于材料提问并给出处；
- 用户希望把审阅结果导出成 Markdown 报告或 JSON。

## 合规边界（必须先确认）

1. 只处理**虚构示例**或**已获明确授权**的材料；遇到真实案卷、他人隐私数据先提示风险并征得确认；
2. 不做人脸识别、身份关联、跨库画像，不接入任何真实警务/政务/金融系统；
3. 输出仅作线索整理与人工复核提示，**不构成事实认定、执法建议或法律意见**；
4. 不要把含真实信息的报告提交到公开仓库。

## 使用方式

### 方式一：直接运行审阅脚本（推荐，零依赖）

```bash
python <仓库>/skills/caselens-review/scripts/review.py <材料目录>
python <仓库>/skills/caselens-review/scripts/review.py <材料目录> --ask "合同总额是多少？"
```

脚本会先自动脱敏，再输出 Markdown 审阅报告（或带出处的问答结果）到标准输出。
支持 `.txt` / `.md` / `.csv` / `.json` / `.docx`（零依赖）；`.pdf` 需 `pip install pypdf`。

### 方式二：调用 MCP 工具

若客户端已按 `docs/MCP.md` 配置 `caselens` MCP Server，可用工具：

- `list_cases`：列出可用案卷
- `get_case_summary` / `get_timeline` / `get_issues`：审阅、时间轴、疑点
- `get_kg`：获取语义知识图谱（时间/人物/公司/城市/费用五类实体与带标签关系，可按 `kind` / `relation` 筛选）
- `search_case` / `ask_case`：带出处的检索与问答
- `analyze_text`：直接分析粘贴文本

### 方式三：启动本地 Web 界面

```bash
python <仓库>/app.py
```

浏览器打开 `http://127.0.0.1:8765`，可上传文件、粘贴文本，使用「语义图谱」标签查看五类实体关系与原文依据，或用「RAG 问答」标签提问。

## 输出规范

1. 先给一句话概览（材料份数、时间节点、疑点数、脱敏数）；
2. 再按优先级列出疑似矛盾，并附原文依据与来源文件名；
3. 附时间轴、要素清单与关键语义关系（谁在何时何地、与哪家公司、涉及多少金额，并注明关系标签与原文依据）；报告中的「语义关系清单」可直接引用；
4. 末尾保留免责声明：「以上为规则提示与原文摘录，不构成事实认定或法律意见」。

## 场景模板

见 `references/scenarios.md`（合同审查、笔录核对、证据清单核对）。
