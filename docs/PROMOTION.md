# CaseLens 推广文案包（v0.7.0）

> 用法：挑选对应平台的正文直接复制发布；图片使用 GitHub raw 链接，可正常外链显示。
> 仓库地址：https://github.com/huangqiang168/caselens
> 发布前请再确认一次仓库为公开状态；所有文案均注明合规边界，请勿夸大能力。

---

## 一、标题备选

1. 零依赖、全离线：我做了一个能把合同/笔录变成语义图谱与带出处问答的案卷审阅助手
2. 不用大模型、不用 API Key，Python 标准库写出 RAG + MCP + 语义知识图谱的文档审阅工具
3. 把一堆合同笔录丢进去，自动生成时间轴、五类实体关系图谱和矛盾疑点（附原文出处）
4. 给法务/合规/审计人的本地离线案卷助手：脱敏、语义图谱、RAG 问答、MCP 全都有
5. 从零依赖到 RAG + MCP + Agent Skill：CaseLens v0.7 开源了，双击 start.bat 就能跑

---

## 二、掘金 / 知乎长文版（推荐主力）

### 正文

看合同、笔录、会议纪要时，最耗时的往往不是「读」，而是把散在多份材料里的**时间、人物、金额、地点对齐，并发现前后矛盾**。

我做了个本地小工具 **CaseLens**，把这些活自动化了：**核心只用 Python 标准库，零第三方依赖、零 API Key、全本地离线**，敏感信息自动脱敏。

项目地址：https://github.com/huangqiang168/caselens

#### 它能做什么

| 能力 | 说明 |
| --- | --- |
| 时间轴 | 跨材料抽日期事件，按时间排序，每条保留来源文件 |
| 语义知识图谱 | 时间 / 人物 / 公司 / 城市 / 费用五类实体分列，连线带「签约、付款、合同总额、经办人、到访、交货至」等标签，点节点看原文依据，可筛选、导出 SVG |
| 疑点提示 | 金额不一致、同日跨城市、时序异常、高频主体、要素缺失，全部可解释 |
| RAG 问答 | 中文二元词 + BM25 零依赖检索，回答**必带原文出处**；可选 chromadb 本地向量与 Ollama |
| MCP Server | 零依赖 stdio，8 个工具（含 `get_kg`），WorkBuddy / Claude Code / Cursor 可直接查案卷 |
| Agent Skill | 内置 `SKILL.md` + 调用脚本 + 合同/笔录/证据清单场景模板 |
| 自定义规则 | 一份 `rules.json` 改词表与阈值，不用改代码 |

语义图谱长这样（虚构示例案卷：28 个实体、69 条关系、16 类关系）：

![CaseLens 语义知识图谱](https://raw.githubusercontent.com/huangqiang168/caselens/main/docs/screenshots/kg.png)

疑点提示与 RAG 问答：

![CaseLens 疑点提示](https://raw.githubusercontent.com/huangqiang168/caselens/main/docs/screenshots/overview.png)

![CaseLens RAG 问答](https://raw.githubusercontent.com/huangqiang168/caselens/main/docs/screenshots/rag.png)

#### 30 秒上手

**最快方式（Windows 新手）**：
1. 下载 [caselens-0.7.0-source.zip](https://github.com/huangqiang168/caselens/releases/download/v0.7.0/caselens-0.7.0-source.zip) 并解压；
2. 装 Python 3.10+，安装时勾选 **Add Python to PATH**；
3. 双击 `start.bat`，浏览器自动打开 `http://127.0.0.1:8765`，内置 2 套虚构示例案卷。

喜欢命令行的也可以：

```bash
git clone https://github.com/huangqiang168/caselens.git
cd caselens
python app.py                    # Web 界面
python app.py --cli              # 生成 Markdown + JSON 报告
python app.py --ask "合同总额是多少？" --case samples/case_001_contract
```

`pip install .` 后还能直接用 `caselens` 和 `caselens-mcp` 两个命令；`.docx` 用标准库直接解析，`.pdf` 需要时再 `pip install pypdf`。

#### 架构思路：核心不动，能力可插拔

最开始只是个零依赖的文本审阅脚本，后来按「核心 → 可选增强 → 外部接入」分层加能力：

- **核心层**：脱敏、抽取、时间轴、语义图谱、规则检查，永远 `python app.py` 一键跑；
- **可选增强**：RAG 的向量后端（`chromadb`，本地确定性向量，不下载模型）、本地 Ollama、PDF 读取；
- **外部接入**：MCP Server、Agent Skill、自定义规则 JSON。

所以哪怕一个可选包都不装，全部核心功能照样可用。GitHub Actions 在 Ubuntu / Windows / macOS × Python 3.10～3.13 共 13 个任务全绿，37 项单元测试通过。

#### 合规边界（很重要）

- 仅用于**虚构示例或已获明确授权**的材料；
- 全本地离线、不联网、不落盘（网页粘贴/上传只在内存处理），身份证号/手机号/银行卡号自动脱敏；
- 输出只是线索整理与人工复核提示，**不构成事实认定或法律意见**；不做人脸识别、身份关联或跨库画像。

如果这个项目对你有帮助，欢迎点个 Star，也欢迎在 Issues 里提规则、词表或新场景 👉 https://github.com/huangqiang168/caselens

---

## 三、V2EX 短帖版

**标题**：做了个零依赖本地案卷/合同审阅工具：语义图谱 + RAG + MCP，双击就能跑

**正文**：

最近把一个小项目整理到 v0.7 了，发给可能用得上的朋友看看：
https://github.com/huangqiang168/caselens

解决的痛点：一堆合同、笔录、会议纪要里，人工对齐时间/人物/金额/地点太累，还容易漏掉前后矛盾。

特点：
- 核心纯 Python 标准库，零依赖、零 API Key、全本地离线，身份证/手机号/银行卡自动脱敏
- 语义知识图谱：时间、人物、公司、城市、费用五类实体分列，连线带关系标签和原文依据，可筛选/高亮/导出 SVG
- RAG 问答：中文 BM25 零依赖，回答必带出处；可选 chromadb 向量和本地 Ollama
- 零依赖 stdio MCP Server（8 个工具）+ Agent Skill
- 自定义词表：`CASEENS_RULES=my_rules.json` 即可改规则，不用动代码
- .docx 标准库直读，.pdf 可选 pypdf

启动：下载 Release 的 zip，解压双击 `start.bat` 即可，或 `python app.py`。
CI 13/13 全绿，37 项测试。仅用于虚构或已授权材料，输出仅供人工复核，不构成法律意见。

欢迎提 Issue / PR，尤其欢迎补充规则词表和场景模板。

---

## 四、X / 微博 / 朋友圈短版

**版本 A（技术向）**：
> 零依赖、全离线、自动脱敏的案卷审阅助手 CaseLens v0.7：时间轴 + 五类实体语义图谱（带关系标签与原文依据）+ RAG 带出处问答 + 8 工具 MCP Server + Agent Skill + JSON 自定义规则。下载 zip 双击 start.bat 就能跑。37 项测试、CI 全绿。仅用于虚构或已授权材料。
> https://github.com/huangqiang168/caselens

**版本 B（场景向）**：
> 把一堆合同、笔录、凭证丢进去，自动生成时间轴、人/公司/城市/费用关系图谱，并提示「合同总额不一致」「同一天出现在两个城市」这类待复核疑点，每条都能点回原文。全本地离线、自动脱敏、零依赖，附 RAG 问答和 MCP。
> https://github.com/huangqiang168/caselens

---

## 五、英文短帖（X / r/LocalLLaMA / Hacker News）

**Title**: CaseLens v0.7 — local-first, core-zero-dependency document review with semantic KG, RAG and MCP

**Body**:
> Built a local-first tool for reviewing contracts, notes and case files — pure Python stdlib for the core, no API key, no cloud, automatic masking of IDs/phones/bank cards.
>
> - Timeline + 5-type semantic knowledge graph (date/person/org/location/amount) with labeled relations and source evidence, SVG export
> - Explainable consistency checks (conflicting amounts, same-day cross-city, unusual date order)
> - Offline Chinese BM25 RAG with mandatory source citations; optional chromadb / local Ollama
> - Zero-dependency stdio MCP server (8 tools incl. get_kg) + installable Agent Skill
> - Custom rules via JSON (`CASEENS_RULES`), `.docx` stdlib parsing, optional `.pdf`
> - CI green across Ubuntu/Windows/macOS × Python 3.10–3.13, 37 unit tests
>
> Download the zip and double-click start.bat (Windows), or `python app.py`.
> For fictional or authorized materials only; outputs are review hints, not legal advice.
>
> https://github.com/huangqiang168/caselens

---

## 六、发布清单与建议

**推荐标签**：`#Python` `#开源` `#RAG` `#MCP` `#知识图谱` `#本地离线` `#隐私保护` `#文档审阅` `#法务科技` `#AIAgent`

**配图（GitHub raw 直链）**：
- 语义图谱：https://raw.githubusercontent.com/huangqiang168/caselens/main/docs/screenshots/kg.png
- 疑点提示：https://raw.githubusercontent.com/huangqiang168/caselens/main/docs/screenshots/overview.png
- RAG 问答：https://raw.githubusercontent.com/huangqiang168/caselens/main/docs/screenshots/rag.png

**发布顺序建议**：
1. 先在 V2EX / 掘金发短帖或长文，拿第一批真实反馈；
2. 根据反馈补一轮 Issues/规则，再发知乎长文与英文版；
3. 发完后观察 GitHub 后台 `Insights → Traffic`，重点看浏览 → Star 转化率与站外来源。

**避坑提醒**：
- 不要使用「AI 自动破案」「代替律师/办案」等表述，会踩合规红线；
- 示例截图均为虚构材料，切勿替换成真实案卷截图；
- 若社区不允许外链，先贴仓库名 `huangqiang168/caselens`，等审核通过再补链接。
