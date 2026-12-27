# 通过 MCP 调用 CaseLens

CaseLens 内置一个**零依赖 stdio MCP Server**（`mcp_server.py`），遵循 MCP 的 JSON-RPC 2.0 标准，
可直接接入 WorkBuddy、Claude Code、Cursor 等支持 MCP 的 AI 客户端，让 AI 直接检索案卷、看时间轴和疑点。

## 1. 配置客户端

在你的 MCP 配置文件（如 `mcp.json`）中增加：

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

Windows 示例（路径用正斜杠，避免转义问题）：

```json
{
  "mcpServers": {
    "caselens": {
      "command": "python",
      "args": ["C:/Users/你的用户名/WorkBuddy/2026-12-27-11-18-09/caselens/mcp_server.py"]
    }
  }
}
```

macOS / Linux 如默认命令是 `python3`，把 `command` 改成 `python3`。配置后重启客户端即可在工具列表中看到 `caselens`。

## 2. 可用工具

| 工具 | 作用 |
| --- | --- |
| `list_cases` | 列出 `samples/` 下的可用案卷（均为虚构示例） |
| `get_case_summary` | 审阅案卷，返回统计、摘要、要素与疑点 |
| `get_timeline` | 获取跨材料时间轴 |
| `get_issues` | 获取疑点与待复核事项（含原文依据） |
| `get_kg` | 获取语义知识图谱（五类实体 + 带标签关系 + 原文依据），支持 `kind` / `relation` / `limit` 筛选 |
| `search_case` | 检索相关原文片段，支持 `bm25` / `vector` |
| `ask_case` | RAG 问答，回答必带原文出处 |
| `analyze_text` | 直接分析粘贴的多份文本，不落盘 |

## 3. 可以这样问 AI

- 「列出 CaseLens 里的案卷，然后告诉我 case_001_contract 有哪些需要复核的疑点」
- 「用 ask_case 查一下：合同总额是多少？把出处列出来」
- 「把这段合同文本传给 analyze_text，帮我生成时间轴」
- 「用 get_kg 看 case_001_contract 里和金额有关的关系，并列出原文依据」

## 4. 安全边界

- 通过标准输入输出（stdio）在本机通信，不监听端口、不联网、不上传；
- 工具只能读取 `samples/` 目录，案卷编号做了严格白名单校验，防止路径穿越；
- 所有输出均经过脱敏，且仅作规则提示与原文检索，不构成事实认定或法律意见；
- 如需接入自己的材料，请仅放入**虚构或已获授权**的文本，且不要提交到公开仓库。

## 5. 手动测试

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python mcp_server.py
```
