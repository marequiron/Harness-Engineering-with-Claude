"""Validate a Claude Code monorepo configuration.

The validator is dependency-free so CI can run it without installing the
project. It checks the CLAUDE.md hierarchy, path-scoped rules, slash commands
and forked skills, and produces a structured report the tests can inspect.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .frontmatter import FrontmatterError, parse_frontmatter

KEBAB_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
# Package CLAUDE.md files import the root config with Claude Code @-import syntax.
IMPORT_RE = re.compile(r"(?m)^@(?P<path>[^\s#]+)\s*$")


@dataclass(frozen=True)
class Check:
    """A single validation result."""

    id: str
    passed: bool
    detail: str = ""


@dataclass
class Report:
    """The collection of checks for one validation run."""

    root: Path
    checks: list[Check] = field(default_factory=list)

    def add(self, check_id: str, passed: bool, detail: str = "") -> None:
        self.checks.append(Check(check_id, passed, detail))

    @property
    def ok(self) -> bool:
        return bool(self.checks) and all(check.passed for check in self.checks)

    @property
    def passed_count(self) -> int:
        return sum(1 for check in self.checks if check.passed)

    @property
    def failed_count(self) -> int:
        return len(self.checks) - self.passed_count

    def failures(self) -> list[Check]:
        return [check for check in self.checks if not check.passed]

    def render(self) -> str:
        status = "OK" if self.ok else "FAIL"
        lines = [f"{status} {self.passed_count}/{len(self.checks)} checks passed"]
        for check in self.checks:
            mark = "PASS" if check.passed else "FAIL"
            suffix = f" - {check.detail}" if check.detail else ""
            lines.append(f"  [{mark}] {check.id}{suffix}")
        return "\n".join(lines)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _glob_has_file(root: Path, pattern: str) -> bool:
    try:
        # ``dir/**`` means "any file under dir". On Python < 3.13 pathlib
        # only yields directories for a trailing ``**``, so handle that form
        # explicitly instead of depending on the interpreter version.
        if pattern.endswith("/**"):
            base = root / pattern[: -len("/**")]
            return base.is_dir() and any(
                candidate.is_file() for candidate in base.rglob("*")
            )
        return any(candidate.is_file() for candidate in root.glob(pattern))
    except (ValueError, NotImplementedError):
        return False


def _package_dirs(root: Path) -> list[Path]:
    packages: list[Path] = []
    for base in ("apps", "packages"):
        base_dir = root / base
        if base_dir.is_dir():
            packages.extend(sorted(path for path in base_dir.iterdir() if path.is_dir()))
    return packages


def _frontmatter(
    path: Path, report: Report, check_id: str
) -> tuple[dict[str, Any], str] | None:
    try:
        return parse_frontmatter(_read(path))
    except FrontmatterError as exc:
        report.add(check_id, False, str(exc))
        return None


def validate(root: Path) -> Report:
    """Validate the monorepo configuration rooted at ``root``."""

    root = Path(root)
    report = Report(root)

    # 1. Root CLAUDE.md and the sections that keep it scannable.
    root_claude = root / "CLAUDE.md"
    root_exists = root_claude.is_file()
    report.add("root_claude_md_exists", root_exists, str(root_claude))
    if root_exists:
        text = _read(root_claude)
        report.add("root_claude_md_title", text.lstrip().startswith("#"), "title heading")
        report.add("root_claude_md_surfaces", "## Surfaces" in text, "surfaces section")
        report.add("root_claude_md_commands", "## Commands" in text, "commands section")

    # 2. Package CLAUDE.md hierarchy. Each package imports the root via @ syntax.
    for package in _package_dirs(root):
        rel = package.relative_to(root).as_posix()
        claude = package / "CLAUDE.md"
        report.add(f"package_claude_md:{rel}", claude.is_file(), rel)
        if not claude.is_file():
            continue
        match = IMPORT_RE.search(_read(claude))
        target = (package / match.group("path").strip()).resolve() if match else None
        detail = f"@{match.group('path').strip()}" if match else "missing @-import of root CLAUDE.md"
        report.add(
            f"package_imports_root:{rel}",
            target == root_claude.resolve() if root_exists else False,
            detail,
        )

    # 3. Path-scoped rules. Every rule needs a glob that matches real files.
    rules_dir = root / ".claude" / "rules"
    rule_files = sorted(rules_dir.glob("*.md")) if rules_dir.is_dir() else []
    report.add("rules_dir_exists", rules_dir.is_dir(), ".claude/rules")
    seen_patterns: set[str] = set()
    duplicated = False
    for rule in rule_files:
        name = rule.stem
        parsed = _frontmatter(rule, report, f"rule_paths:{name}")
        if parsed is None:
            continue
        meta, body = parsed
        paths = meta.get("paths") or []
        if isinstance(paths, str):
            paths = [paths]
        report.add(f"rule_paths:{name}", bool(paths), ", ".join(paths))
        matched = [pattern for pattern in paths if _glob_has_file(root, pattern)]
        report.add(
            f"rule_glob:{name}",
            bool(matched),
            ", ".join(matched) or "no matching files",
        )
        report.add(f"rule_body:{name}", bool(body.strip()), f"{len(body.strip())} chars")
        for pattern in paths:
            if pattern in seen_patterns:
                duplicated = True
            seen_patterns.add(pattern)
    report.add("rules_unique", not duplicated, "no duplicated path globs")

    # 4. Slash commands with frontmatter and a body.
    commands_dir = root / ".claude" / "commands"
    command_files = sorted(commands_dir.glob("*.md")) if commands_dir.is_dir() else []
    report.add("commands_dir_exists", commands_dir.is_dir(), ".claude/commands")
    for command in command_files:
        name = command.stem
        parsed = _frontmatter(command, report, f"command_frontmatter:{name}")
        if parsed is None:
            continue
        meta, body = parsed
        report.add(
            f"command_frontmatter:{name}",
            bool(meta.get("description")),
            str(meta.get("description", "")) or "missing description",
        )
        report.add(f"command_body:{name}", bool(body.strip()), f"{len(body.strip())} chars")
        report.add(f"command_name:{name}", bool(KEBAB_RE.match(name)), name)

    # 5. Forked skills. The directory name must match the declared name.
    skills_dir = root / ".claude" / "skills"
    skill_files = sorted(skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []
    report.add("skills_dir_exists", skills_dir.is_dir(), ".claude/skills")
    for skill in skill_files:
        directory = skill.parent.name
        parsed = _frontmatter(skill, report, f"skill_context_fork:{directory}")
        if parsed is None:
            continue
        meta, body = parsed
        declared = str(meta.get("name", ""))
        report.add(
            f"skill_dir_name:{directory}",
            declared == directory,
            declared or "missing name",
        )
        report.add(
            f"skill_context_fork:{directory}",
            str(meta.get("context", "")).strip() == "fork",
            str(meta.get("context", "")) or "missing context",
        )
        report.add(
            f"skill_description:{directory}",
            bool(str(meta.get("description", "")).strip()),
            "description present" if meta.get("description") else "missing description",
        )
        report.add(f"skill_name_format:{directory}", bool(KEBAB_RE.match(directory)), directory)
        report.add(
            f"skill_agent:{directory}",
            bool(meta.get("agent")),
            str(meta.get("agent", "")) or "missing agent",
        )
        report.add(f"skill_body:{directory}", bool(body.strip()), f"{len(body.strip())} chars")

    return report
