---
name: agent-skill-doctor
description: Bilingual Chinese and English pre-publish health check for Agent Skills. Validate SKILL.md frontmatter, folder structure, broken local links, placeholders, dangerous commands, likely secrets, and missing licenses, with a concrete repair list. 中英双语技能体检：检查 SKILL.md frontmatter、目录结构、失效本地链接、占位符、危险命令、疑似密钥和缺失许可证，并给出可执行的修复清单。Use before publishing a skill, installing a third-party skill, or running skill-repository CI.
---

# Agent Skill Doctor

在发布或安装技能前做一次体检。目标不是给技能打主观分，而是找出会让它无法触发、无法运行或带来安全风险的具体问题。

## Language / 语言

- Reply in the user's language. Chinese input gets a Chinese report; English
  input gets an English report. 中文输入用中文汇报，英文输入用英文汇报。
- Run the validator with `--lang zh` or `--lang en` to match.

## English summary

Check structure first: `SKILL.md` exists, frontmatter has a valid `name` and
a clear `description`, and README and license are present. Then check content:
local Markdown links resolve, no unfinished placeholders, code fences close.
Then check safety: no download-and-execute commands, no recursive deletion of
system folders, no overly broad permissions, no dynamic remote code, and no
likely plaintext API keys, tokens, passwords, or private keys. Report errors,
warnings, and passed checks with file, line, and repair steps. Static scanning
cannot prove a skill is absolutely safe.

## 使用方法

```bash
python3 scripts/validate_skill.py path/to/skill
python3 scripts/validate_skill.py path/to/skill --json
python3 scripts/validate_skill.py path/to/skill --strict
python3 scripts/validate_skill.py path/to/skill --lang en
python3 scripts/validate_skill.py path/to/skill --lang zh
```

- 默认模式：发现错误时退出码为 `1`，只有警告时退出码为 `0`。
- `--strict`：警告也让退出码为 `1`，适合 CI。
- `--json`：输出机器可读报告。

## 检查项目

### 结构

- 根目录必须有 `SKILL.md`。
- 建议有 `README.md` 和 `LICENSE`。
- `SKILL.md` 必须以 YAML frontmatter 开头。
- frontmatter 必须包含非空的 `name` 与 `description`。
- `name` 只能使用小写字母、数字和连字符，且不能以连字符开头或结尾。
- `description` 应说明技能做什么、何时使用；过短会警告。

### 内容

- Markdown 本地链接指向的文件必须存在。
- 未完成的待办标记和模板占位符会警告。
- 正文过短会警告，因为执行者可能拿不到足够步骤。
- 代码块未闭合会报错。

### 安全

以下内容会报错或警告，发布前必须逐项确认：

- 下载脚本后不检查就直接交给 shell 执行；
- 递归删除系统目录、把权限放宽到全员可写、关闭系统安全功能；
- `eval`、动态执行远程代码；
- 看起来像 API Key、Token、密码或私钥的明文；
- 要求把密钥粘贴到聊天、日志或普通配置文件中。

安全扫描只能发现明显风险，不能证明技能绝对安全。安装第三方技能前仍要人工阅读脚本和权限要求。

## 修复顺序

1. 先修错误：缺文件、frontmatter 无效、失效链接、疑似密钥、危险命令。
2. 再修警告：描述太短、缺许可证、占位符、README 不完整。
3. 重新运行校验，直到默认模式通过。
4. 发布到 GitHub 前再用 `--strict` 跑一次。
5. 最后人工检查：触发条件是否清楚、步骤是否可执行、失败时是否有退路。

## 输出要求

汇报时按“错误 / 警告 / 已通过”分组。每项写清文件、行号和修复方法，不要只说“有问题”。没有发现问题时也要说明扫描范围和局限。
