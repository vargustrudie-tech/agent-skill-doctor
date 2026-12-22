# Agent Skill Doctor

Give an Agent Skill a health check before publishing or installing it.

`agent-skill-doctor` is an original Agent Skill with a zero-dependency
validator that finds:

- Missing `SKILL.md` or broken frontmatter that stops discovery
- Invalid `name` format or a `description` too short to trigger reliably
- Broken local links in Markdown files
- Unfinished placeholders shipped by accident
- Dangerous commands such as download-and-execute and overly broad permissions
- Likely plaintext API keys, tokens, passwords, or private keys
- Missing README or license

Chinese documentation: [README.zh-CN.md](README.zh-CN.md)

## Quick start

```bash
python3 scripts/validate_skill.py examples/good-skill
python3 scripts/validate_skill.py /path/to/your-skill --strict
python3 scripts/validate_skill.py /path/to/your-skill --lang en
python3 scripts/validate_skill.py /path/to/your-skill --lang zh
```

Reports group errors and warnings with file names and line numbers.
Use `--json --strict` in CI.

## Use as a skill

Place this repository in your agent's skills directory and invoke
`agent-skill-doctor` before publishing or installing a skill.
See [SKILL.md](SKILL.md) for the full checklist and repair order.

## Limits

This is a static scanner. It finds obvious structure and safety problems;
it cannot prove a third-party skill is absolutely safe. Read scripts,
permission requests, and data destinations before installing.

## License

MIT
Created by Baize: https://www.agensi.io/creators/baize
