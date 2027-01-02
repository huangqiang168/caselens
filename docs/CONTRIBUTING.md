# 参与贡献

欢迎提 Issue、补规则、加示例或改文档。对 Python 新手也很友好——每个模块都有中文注释。

## 本地运行

```bash
python app.py            # 启动 Web 界面
python app.py --cli      # 生成示例报告
python -m unittest discover -s tests -v
```

## 最容易上手的贡献方向

1. **增加疑点规则**：在 `caselens/checks.py` 新增一个 `check_xxx()` 函数，并在 `run_all_checks()` 中注册；
2. **扩充示例**：在 `samples/` 新增一个虚构案卷目录（务必使用代称与虚构号码）；
3. **优化中文抽取**：改进 `caselens/extractor.py` 的正则并补对应测试；
4. **改进界面**：修改 `web/index.html`、`web/style.css`、`web/app.js`，纯原生前端无需构建；
5. **扩充默认规则**：修改 `caselens/config.py` 的 `DEFAULT_RULES` 并同步 `caselens/rules.json`，补 `tests/test_config.py`。

> 不想改代码也能定制词表：复制 `caselens/rules.json` 后用 `CASEENS_RULES=my_rules.json` 运行即可。

## 提交前检查

- 不提交任何真实个人数据、真实案卷或 API Key；
- 新增规则请附单元测试，说明触发条件与误报边界；
- 提交信息简洁，例如 `feat: 增加日期先后冲突检查`。

## 行为准则

友善、就事论事、尊重合规边界。
