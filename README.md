# CaseLens · 案卷/文档智能审阅助手

> 把一堆合同、笔录、公文、凭证丢进来，自动梳理**时间轴、要素清单、关系图谱与待复核疑点**。
> 纯 Python 标准库、**零依赖、零 API Key、全本地离线**，敏感信息自动脱敏。

[![CI](https://github.com/huangqiang168/caselens/actions/workflows/ci.yml/badge.svg)](https://github.com/huangqiang168/caselens/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-37%20passed-brightgreen.svg)](tests/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Offline](https://img.shields.io/badge/100%25%20Offline-0d9488.svg)](docs/COMPLIANCE.md)
[![Core Zero Dependencies](https://img.shields.io/badge/Core%20Deps-0-orange.svg)](requirements.txt)
[![v0.7](https://img.shields.io/badge/version-0.7.0-2563eb.svg)](docs/ROADMAP.md)

**English**: [See English section below](#english)

---

## ✨ 为什么做这个

看卷宗、合同、会议纪要时，最费时间的往往不是"读"，而是**把散在多份材料里的时间、人物、金额、地点对齐，并发现前后矛盾**。
CaseLens 用可解释的中文规则把这件事自动化：

| 能力 | 说明 |
| --- | --- |
| 🕒 时间轴自动生成 | 跨材料抽取日期事件，按时间排序，保留原文出处 |
| 👤 要素抽取 | 人物、机构、地点、金额、主题标签一键汇总 |
| 🧠 语义知识图谱 | 时间 / 人物 / 公司 / 城市 / 费用五类实体分列展示，每条边带**关系标签与原文依据**，可按类型与关系筛选、点击高亮、导出 SVG |
| 🕸️ 共现关系图 | 保留旧版同句共现图作为兼容数据（`graph` 字段） |
| ⚠️ 矛盾与疑点提示 | 金额不一致、同日跨城市、时序异常、高频主体、要素缺失 |
| 🔒 自动脱敏 | 身份证号、手机号、银行卡号在导出前自动打码，原文不出本机 |
| 📄 一键导出 | Markdown 审阅报告 + 结构化 JSON |
| 🌐 本地 Web 界面 | `python app.py` 打开浏览器即可用，支持粘贴文本或**直接上传文件** |
| 📥 多格式导入 | `.txt` / `.md` / `.csv` / `.json` / `.docx`（零依赖），`.pdf`（可选 `pypdf`） |
| 💬 RAG 问答 | 直接问案卷内容，中文 BM25 检索零依赖，回答**必带原文出处**；可选向量检索与本地 Ollama |
| 🔌 MCP Server | 零依赖 stdio MCP 服务，WorkBuddy / Claude Code / Cursor 可直接检索案卷、时间轴与疑点 |
| 🧩 Agent Skill | 内置 `skills/caselens-review`，含 `SKILL.md`、调用脚本与合同/笔录/证据清单场景模板 |
| ⚙️ 自定义规则 | 一份 JSON 即可扩展金额事项词表、时序关键词、主题词典与高频主体阈值，零代码改规则 |

**不需要大模型、不需要 API Key、核心不需要 `pip install`**——`.docx` 用 Python 标准库直接解析，规则全部写在 `caselens/extractor.py` 与 `caselens/checks.py` 里，改一行就能扩展。

---

## 🚀 30 秒快速开始

**不用 Git、不用记命令（Windows 新手推荐）**：

1. 下载 [caselens-0.7.0-source.zip](https://github.com/huangqiang168/caselens/releases/download/v0.7.0/caselens-0.7.0-source.zip) 并解压；
2. 安装 Python 3.10+（[下载地址](https://www.python.org/downloads/)，安装时**勾选 Add Python to PATH**）；
3. **双击 `start.bat`** —— 浏览器会自动打开 **http://127.0.0.1:8765**，内置 2 套虚构示例案卷；用完关闭黑窗口即可。

macOS / Linux：解压后运行 `sh start.sh`，同样会自动打开浏览器。

**用 Git 启动**：

```bash
git clone https://github.com/huangqiang168/caselens.git
cd caselens
python app.py
```

需要命令行调用时可 `pip install .`（核心依旧零依赖），获得 `caselens` 与 `caselens-mcp` 两个命令；若提示「找不到命令」，把 Python 的 `Scripts` 目录加入系统 PATH，或直接用 `python app.py`。Web 界面仍建议从源码目录运行 `python app.py` 或双击 `start.bat`。

命令行模式（批量生成报告到 `output/`）：

```bash
python app.py --cli
python app.py --cli --case samples/case_001_contract
python app.py --ask "合同总额是多少？" --case samples/case_001_contract
```

### 导入自己的材料

| 方式 | 操作 | 支持的格式 |
| --- | --- | --- |
| 文件夹批量导入 | 在 `samples/` 下新建文件夹，把材料放进去，刷新网页后点左侧案卷名 | `.txt` `.md` `.csv` `.json` `.docx` `.pdf` |
| 网页上传 | 点「粘贴文本 / 上传文件审阅」→「选择本地文件（可多选）」 | 同上，内存解析不落盘 |
| 直接粘贴 | 在同一个弹窗里粘贴文字，可添加多份材料 | 任意文本 |

> **PDF 是可选项**：需要读取 PDF 时运行 `pip install pypdf`；未安装时程序会给出清晰提示，其它格式照常可用。
> 扫描件/图片型 PDF 没有文字层，需先做 OCR。文本文件请保存为 UTF-8 编码；单份材料上限 20 MB。

### 自定义规则与词表（无需改代码）

默认规则模板在 `caselens/rules.json`，复制一份修改后用环境变量 `CASEENS_RULES` 指定即可，Web / CLI / MCP / Skill 全部生效：

```bash
cp caselens/rules.json my_rules.json
# 编辑 my_rules.json，例如往 amount_labels 里加「质保金」、往 topics 里加自己的主题词
CASEENS_RULES=my_rules.json python app.py --cli
```

Windows PowerShell：`$env:CASEENS_RULES = "my_rules.json"` 后再运行 `python app.py`。

可覆盖四项：`amount_labels`（金额一致性事项词表）、`date_event_keywords`（时序事件词表）、`topics`（主题词典）、`high_frequency_threshold`（高频主体阈值）。只需写想改的字段，其余自动沿用默认值；规则错误或文件缺失会给出清晰提示。

### RAG 问答的可选增强

默认模式使用**中文二元词 + BM25** 检索，零依赖、完全离线，回答为原文摘录并带 `[来源：文件名]`。
需要更自然的回答或向量检索时：

```bash
pip install chromadb          # 可选：向量检索后端（本地确定性向量，不下载模型）
# 本地 Ollama 用户可在网页勾选「本地 Ollama 生成」，默认模型 qwen2.5:7b
# 可用环境变量 CASEENS_OLLAMA_HOST / CASEENS_OLLAMA_MODEL 调整
```

### 接入 MCP 客户端

`mcp_server.py` 是零依赖 stdio MCP Server，在 AI 客户端的 `mcp.json` 里加一项即可：

```json
{
  "mcpServers": {
    "caselens": {
      "command": "python",
      "args": ["<项目绝对路径>/mcp_server.py"]
    }
  }
}
```

提供 `list_cases`、`get_case_summary`、`get_timeline`、`get_issues`、`get_kg`、`search_case`、`ask_case`、`analyze_text` 八个工具；其中 `get_kg` 可按实体类型或关系筛选语义图谱。详见 [docs/MCP.md](docs/MCP.md)。

### 作为 Agent Skill 使用

仓库内置 `skills/caselens-review/`（含 `SKILL.md`、`scripts/review.py` 与 `references/scenarios.md`），
复制到你的技能目录即可让 AI 助手按合规流程调用 CaseLens：

```bash
python skills/caselens-review/scripts/review.py samples/case_001_contract
python skills/caselens-review/scripts/review.py samples/case_001_contract --ask "合同总额是多少？"
```

---

## 🖼️ 界面预览

**疑点提示**：按优先级列出疑似矛盾，每条都附原文出处。

![CaseLens 疑点提示界面](docs/screenshots/overview.png)

**语义图谱**：时间、人物、公司/机构、城市/地点、费用/金额五类实体按列排布，连线标注「签约、付款、合同总额、经办人、到访、交货至」等关系，点击节点即显示关联与原文依据，支持筛选与导出 SVG。

![CaseLens 语义图谱界面](docs/screenshots/kg.png)

**RAG 问答**：选中案卷后切到「RAG 问答」标签直接提问，每条回答都附原文出处。

![CaseLens RAG 问答界面](docs/screenshots/rag.png)

> 也可以直接运行 `python app.py` 体验时间轴、要素清单、文件上传与文本即时审阅。

---

## 📂 项目结构

```text
caselens/
├── app.py                     # 命令行 + 本地 Web 服务入口
├── mcp_server.py              # 零依赖 stdio MCP Server
├── pyproject.toml             # pip 安装与命令入口配置
├── .github/                   # CI（3 系统 × Python 3.10~3.13）与 Issue/PR 模板
├── caselens/
│   ├── config.py              # 自定义规则加载与合并
│   ├── rules.json             # 可直接复制修改的默认规则模板
│   ├── loaders.py             # 多格式读取（docx 零依赖 / pdf 可选 pypdf）
│   ├── rag.py                 # 中文切片、BM25 检索与带出处问答
│   ├── vector.py              # 可选向量检索（chromadb）
│   ├── extractor.py           # 脱敏、日期/金额/实体/主题抽取
│   ├── timeline.py            # 时间轴构建
│   ├── graph.py               # 旧版共现关系图谱数据
│   ├── kg.py                  # 语义知识图谱（五类实体 + 带标签关系 + 原文依据）
│   ├── checks.py              # 可解释的疑点规则
│   ├── analyzer.py            # 审阅流水线总调度
│   └── report.py              # Markdown / JSON 导出
├── web/                       # 原生 HTML/CSS/JS 界面（无 CDN）
├── samples/                   # 2 套完全虚构的示例案卷
├── skills/caselens-review/    # Agent Skill：SKILL.md + 脚本 + 场景模板
├── docs/                      # 合规说明、MCP 配置、贡献指南、路线图
└── tests/                     # 单元测试（python -m unittest）
```

## ⚙️ 审阅流程

```text
材料输入 → 敏感信息脱敏 → 要素/日期/金额抽取
        → 时间轴 + 语义知识图谱 + 规则检查 → 人工复核报告
```

所有规则都是**提示而非结论**：输出会给出"依据原文"，由人做最终判断。

---

## 🛡️ 合规与边界

本项目定位为**文档整理与人工复核辅助工具**，不是执法系统：

- 仅处理**虚构示例**或**已获授权**的材料，示例数据均为编造姓名与测试号码；
- 不做人脸识别、声纹识别、身份关联或跨库人肉检索；
- 不接入任何真实警务/政务/银行系统，不采集、不联网、不上传；
- 输出仅作线索整理与复核提示，**不构成事实认定、执法建议或法律意见**。

详见 [docs/COMPLIANCE.md](docs/COMPLIANCE.md)。

---

## 🗺️ 路线图

- [x] 零依赖离线运行与自动脱敏
- [x] 时间轴、要素清单、关系图谱、疑点规则
- [x] 本地 Web 界面与粘贴文本即时审阅
- [x] v0.2：`.docx` 零依赖解析 + `.pdf` 可选读取 + 网页直接上传文件
- [x] v0.3：RAG 问答（中文 BM25 零依赖 + 原文出处 + 可选向量/Ollama）
- [x] v0.4：零依赖 stdio MCP Server + 可选向量后端 + 客户端配置文档
- [x] v0.5：Agent Skill 封装（`SKILL.md` + 调用脚本 + 合同/笔录/证据清单模板）
- [x] v0.6：语义知识图谱（五类实体 + 关系标签 + 原文依据 + 筛选/高亮/导出 SVG）+ MCP `get_kg`
- [x] v0.7：自定义规则与词表（`CASEENS_RULES`）+ GitHub Actions CI + `pip install .` + Issue/PR 模板
- [ ] 报告对比：多份材料版本差异提示
- [ ] 多语言 / 英文界面

欢迎提 Issue 和 PR，见 [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)。

---

## ⭐ 如果对你有帮助

点个 Star 就是最好的支持，也欢迎把项目分享给做**法务、合规、审计、文档整理**的朋友。
想一起加规则或做新场景，直接在 Issues 里聊聊。

---

## English

**CaseLens** is a local-first, core-zero-dependency document review assistant for case files,
contracts, meeting notes and compliance documents. It reads `.txt`, `.md`, `.csv`, `.json`,
`.docx` (stdlib, no extras) and optionally `.pdf` (`pip install pypdf`).

Features:
- **Chronological timeline** and entity lists (people / organizations / locations / amounts / topics)
- **Semantic knowledge graph**: five entity types (date, person, organization, location, amount) in columns, labeled relations (`signed`, `payment`, `contract total`, `visited`, `delivered to`…) with source-file evidence, filters, highlight and SVG export
- **Explainable checks**: conflicting amounts, same-day cross-city records, unusual date order, high-frequency entities
- **Offline RAG Q&A** (Chinese BM25 + optional `chromadb` vector backend / local Ollama) with source citations
- **Zero-dependency MCP server** (8 tools, including `get_kg`) and an installable **Agent Skill**
- **Custom rules via JSON** (`CASEENS_RULES`) — extend vocabularies and thresholds without code changes
- Sensitive IDs, phone numbers and bank cards are automatically masked before export; no API key, no cloud, no third-party packages for core features

```bash
python app.py            # open http://127.0.0.1:8765
python app.py --cli      # generate Markdown + JSON reports into output/
python app.py --ask "合同总额是多少？" --case samples/case_001_contract
```

> For fictional or authorized materials only. Not a law-enforcement or legal-advice system.

## License

[MIT](LICENSE)
