# 路线图

## v0.1 · 已发布
- [x] 零依赖本地审阅流水线
- [x] 脱敏、要素抽取、时间轴、共现关系图谱
- [x] 6 类可解释疑点规则
- [x] Markdown / JSON 报告导出
- [x] 本地 Web 界面与文本即时审阅
- [x] 2 套虚构示例案卷

## v0.2 · 已发布
- [x] `.docx` 零依赖解析（标准库 zipfile + XML）
- [x] `.pdf` 可选读取（`pip install pypdf`，未装时给出清晰提示）
- [x] 网页直接上传文件（多选、内存解析、不落盘，单份 ≤ 20 MB）
- [x] 新增虚构 `.docx` 示例与 12 项单元测试

## v0.3 · 已发布
- [x] RAG 问答：中文二元词 + BM25 检索，零依赖、全离线
- [x] 回答必带原文出处与来源文件，脱敏后再检索
- [x] 可选向量检索后端（chromadb，本地确定性向量，不下载模型）
- [x] 可选本地 Ollama 生成自然语言回答（默认关闭）
- [x] 网页问答面板 + `/api/ask` + CLI `--ask`
- [x] 17 项单元测试

## v0.4 · 已发布
- [x] 零依赖 stdio MCP Server（initialize / tools/list / tools/call）
- [x] 7 个工具：list_cases / get_case_summary / get_timeline / get_issues / search_case / ask_case / analyze_text
- [x] 案卷编号白名单校验防止路径穿越，输出脱敏
- [x] 客户端配置文档 docs/MCP.md（WorkBuddy / Claude Code / Cursor）
- [x] 24 项单元测试

## v0.5 · 已发布
- [x] Agent Skill 封装：`skills/caselens-review/SKILL.md` + `scripts/review.py`
- [x] 场景模板：合同审查、笔录核对、证据与材料清单核对
- [x] 26 项单元测试全部通过

## v0.6 · 已发布
- [x] `caselens/kg.py`：时间 / 人物 / 公司 / 城市 / 费用五类实体，带语义标签的关系（签约、付款、合同总额、经办人、到访、交货至…）
- [x] 每条关系保留来源文件与原文依据，基于脱敏文本构建
- [x] 网页分列语义图谱：按类型/关系筛选、点击节点高亮并查看证据、导出 SVG
- [x] `analyzer` 新增 `kg` 字段与 `kg_*` 统计；报告新增「语义关系清单」章节
- [x] MCP 新增 `get_kg` 工具（可按 kind / relation / limit 筛选）
- [x] 32 项单元测试全部通过

## v0.7 · 已发布
- [x] 自定义规则与词表：`caselens/config.py` + `caselens/rules.json`，通过 `CASEENS_RULES` 覆盖金额标签、时序词表、主题词典与高频阈值
- [x] GitHub Actions CI：Ubuntu / Windows / macOS × Python 3.10～3.13，全量单测 + CLI + MCP 协议 + 安装验证
- [x] `pyproject.toml`：支持 `pip install .` 与 `caselens` / `caselens-mcp` 命令入口，可选依赖分组 pdf / vector
- [x] Issue / PR 模板与 README 徽章、英文特性说明、Release 源码压缩包
- [x] 37 项单元测试全部通过

## 后续 · 探索中
- [ ] 报告对比：多份材料版本差异提示
- [ ] 图谱布局交互（拖拽节点、缩放）
- [ ] 英文界面与多语言文档

欢迎在 Issues 中投票决定下一个优先级。
