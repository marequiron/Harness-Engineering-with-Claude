"""Shared fixture builders for the validator tests."""

from __future__ import annotations

from pathlib import Path


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def build_minimal_monorepo(root: Path) -> Path:
    """Create the smallest configuration the validator accepts."""

    write(
        root / "CLAUDE.md",
        "# Team\n\n## Surfaces\n- apps/api\n\n## Commands\n- /review\n",
    )
    write(
        root / "apps" / "api" / "CLAUDE.md",
        "<!-- extends: ../../CLAUDE.md -->\n# api\n",
    )
    write(root / "apps" / "api" / "src" / "users.ts", "export {};\n")
    write(
        root / ".claude" / "rules" / "api.md",
        '---\npaths:\n  - "apps/api/**"\n---\n# rule\nKeep errors typed.\n',
    )
    write(
        root / ".claude" / "commands" / "review.md",
        "---\ndescription: Review a change\n---\nReview the diff.\n",
    )
    write(
        root / ".claude" / "skills" / "incident-triage" / "SKILL.md",
        "---\n"
        "name: incident-triage\n"
        "description: Triage incidents\n"
        "context: fork\n"
        "agent: general-purpose\n"
        "---\n"
        "Triage steps.\n",
    )
    return root


def check(report, check_id: str):
    return next(item for item in report.checks if item.id == check_id)
