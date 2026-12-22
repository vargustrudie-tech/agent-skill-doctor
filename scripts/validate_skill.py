#!/usr/bin/env python3
"""Validate an Agent Skill directory before publishing or installing it.

Standard library only. Checks structure, frontmatter, local Markdown links,
unfinished placeholders, obvious dangerous commands, and likely secrets.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

TEXT_SUFFIXES = {".md", ".txt", ".py", ".sh", ".js", ".ts", ".json", ".yaml", ".yml", ".toml"}
PLACEHOLDER_RE = re.compile(
    r"\b(TODO|FIXME|Lorem ipsum)\b|<your[-_ ][a-z0-9_-]+>|example\.com/(?:todo|placeholder)",
    re.IGNORECASE,
)
DANGEROUS = [
    (re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:sh|bash|zsh)\b", re.I),
     "下载内容后直接交给 shell 执行"),
    (re.compile(r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+/(?:\s|$)", re.I),
     "递归强制删除根目录"),
    (re.compile(r"\bchmod\s+(?:-R\s+)?777\b", re.I), "把文件权限放宽到 777"),
    (re.compile(r"\b(?:eval|exec)\s*\(", re.I), "动态执行代码，需要人工确认输入来源"),
]
SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "疑似私钥"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"), "疑似 API Key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "疑似 GitHub Token"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "疑似 AWS Access Key"),
    (re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
     "疑似明文凭据"),
]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


@dataclass
class Issue:
    level: str
    path: str
    line: int | None
    message: str


def relative(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def parse_frontmatter(text: str) -> tuple[dict[str, str], int] | tuple[None, int]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, 0
    data: dict[str, str] = {}
    for index, line in enumerate(lines[1:], start=2):
        if line.strip() == "---":
            return data, index
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*?)\s*$", line)
        if match:
            value = match.group(2).strip().strip("'\"")
            data[match.group(1)] = value
    return None, 0


def check_links(path: Path, root: Path, text: str, issues: list[Issue]) -> None:
    for match in LINK_RE.finditer(text):
        target = match.group(1).strip().strip("<>")
        if not target or target.startswith(("#", "mailto:", "tel:")):
            continue
        parsed = urlparse(target)
        if parsed.scheme in {"http", "https", "ftp"}:
            continue
        local = unquote(parsed.path)
        if not local:
            continue
        destination = (path.parent / local).resolve()
        if not destination.exists():
            line = text.count("\n", 0, match.start()) + 1
            issues.append(Issue("error", relative(path, root), line,
                                f"本地链接不存在：{target}"))


def check_text(path: Path, root: Path, text: str, issues: list[Issue]) -> None:
    rel = relative(path, root)
    # The validator necessarily contains the patterns it searches for.
    is_self = path.resolve() == Path(__file__).resolve()
    for number, line in enumerate(text.splitlines(), start=1):
        if is_self:
            continue
        if PLACEHOLDER_RE.search(line):
            issues.append(Issue("warning", rel, number, "发现未完成占位符"))
        for pattern, message in DANGEROUS:
            if pattern.search(line):
                level = "warning" if "动态执行" in message else "error"
                issues.append(Issue(level, rel, number, message))
        for pattern, message in SECRET_PATTERNS:
            if pattern.search(line):
                issues.append(Issue("error", rel, number, message))
    if path.suffix.lower() == ".md" and text.count("```") % 2:
        issues.append(Issue("error", rel, None, "Markdown 代码块未闭合"))
    if path.suffix.lower() == ".md":
        check_links(path, root, text, issues)


def validate(root: Path) -> list[Issue]:
    root = root.resolve()
    issues: list[Issue] = []
    if not root.is_dir():
        return [Issue("error", str(root), None, "技能目录不存在")]

    skill_file = root / "SKILL.md"
    if not skill_file.is_file():
        issues.append(Issue("error", "SKILL.md", None, "缺少 SKILL.md"))
    else:
        text = read_text(skill_file)
        if text is None:
            issues.append(Issue("error", "SKILL.md", None, "SKILL.md 不是有效的 UTF-8 文本"))
        else:
            frontmatter, end_line = parse_frontmatter(text)
            if frontmatter is None:
                issues.append(Issue("error", "SKILL.md", 1, "缺少有效的 YAML frontmatter"))
            else:
                name = frontmatter.get("name", "")
                description = frontmatter.get("description", "")
                if not name:
                    issues.append(Issue("error", "SKILL.md", 2, "frontmatter 缺少 name"))
                elif not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
                    issues.append(Issue("error", "SKILL.md", 2,
                                        "name 只能使用小写字母、数字和单个连字符"))
                if not description:
                    issues.append(Issue("error", "SKILL.md", 3, "frontmatter 缺少 description"))
                elif len(description) < 40:
                    issues.append(Issue("warning", "SKILL.md", 3,
                                        "description 太短，应说明做什么和何时使用"))
                body = "\n".join(text.splitlines()[end_line:]).strip()
                if len(body) < 200:
                    issues.append(Issue("warning", "SKILL.md", end_line + 1,
                                        "正文太短，执行步骤可能不够清楚"))

    if not (root / "README.md").is_file():
        issues.append(Issue("warning", "README.md", None, "缺少 README.md"))
    if not any((root / name).is_file() for name in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        issues.append(Issue("warning", "LICENSE", None, "缺少许可证文件"))

    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(part in {".git", "__pycache__"} for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {"LICENSE"}:
            continue
        text = read_text(path)
        if text is None:
            issues.append(Issue("warning", relative(path, root), None, "无法按 UTF-8 读取"))
            continue
        check_text(path, root, text, issues)
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="检查 Agent Skill 目录")
    parser.add_argument("path", type=Path, help="技能目录")
    parser.add_argument("--strict", action="store_true", help="警告也返回失败")
    parser.add_argument("--lang", choices=("zh", "en"), default="zh", help="报告语言 / report language")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()

    issues = validate(args.path)
    errors = [issue for issue in issues if issue.level == "error"]
    warnings = [issue for issue in issues if issue.level == "warning"]
    passed = not errors and (not args.strict or not warnings)

    if args.json:
        print(json.dumps({
            "path": str(args.path.resolve()),
            "passed": passed,
            "errors": [asdict(issue) for issue in errors],
            "warnings": [asdict(issue) for issue in warnings],
        }, ensure_ascii=False, indent=2))
    else:
        en = args.lang == "en"
        print(f"{'Checked' if en else '检查目录'}: {args.path.resolve()}" if en else f"检查目录：{args.path.resolve()}")
        for title, group in ((("Errors" if en else "错误"), errors), (("Warnings" if en else "警告"), warnings)):
            print(f"\n{title} ({len(group)})" if en else f"\n{title}（{len(group)}）")
            if not group:
                print("- None" if en else "- 无")
            for issue in group:
                location = issue.path + (f":{issue.line}" if issue.line else "")
                print(f"- {location}：{issue.message}")
        if en:
            print(f"\nResult: {'passed' if passed else 'failed'}")
            print("Note: static scanning cannot prove a skill is absolutely safe; read third-party scripts manually.")
        else:
            print(f"\n结果：{'通过' if passed else '未通过'}")
            print("说明：这是静态扫描，不能证明技能绝对安全；第三方脚本仍需人工阅读。")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
