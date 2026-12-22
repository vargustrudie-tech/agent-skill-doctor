# Agent Skill Doctor

发布技能到 GitHub 前，先给它做一次体检。

`agent-skill-doctor` 是一个原创的 Agent Skill 和零依赖校验脚本，用来发现：

- `SKILL.md` 缺失或 frontmatter 写错，导致技能无法被发现；
- `name` 格式不规范、`description` 太短，触发条件不清楚；
- README 里的本地链接失效；
- 还没写完的占位符被一起发布；
- 下载后直接执行、过宽权限等危险命令；
- API Key、Token、私钥等疑似明文凭据；
- 缺少 README 或许可证。

## 快速使用

```bash
git clone https://github.com/vargustrudie-tech/agent-skill-doctor.git
cd agent-skill-doctor
python3 scripts/validate_skill.py examples/good-skill
python3 scripts/validate_skill.py /path/to/your-skill --strict
```

输出会按错误和警告分组，并标出文件与行号。CI 中可使用 `--json --strict`。

## 作为技能使用

把本仓库放进 Agent 的 skills 目录，然后在发布或安装技能前调用
`agent-skill-doctor`。完整检查与修复顺序见 [`SKILL.md`](SKILL.md)。

## 边界

这是静态扫描工具，只能发现明显的结构和安全问题，不能证明第三方技能绝对安全。
安装前仍应人工阅读脚本、权限要求和数据去向。

## License

MIT
作者：白泽 https://www.agensi.io/creators/baize
