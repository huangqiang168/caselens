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

## 后续 · 探索中
- [ ] 自定义规则与词表（`rules.yaml`）
- [ ] 报告对比：多份材料版本差异提示
- [ ] 关系图谱交互（拖拽、筛选、导出图片）
- [ ] 英文界面与多语言文档

欢迎在 Issues 中投票决定下一个优先级。
