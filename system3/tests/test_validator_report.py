"""Checks for the report shape and negative cases."""

from __future__ import annotations

from pathlib import Path

from team_config.validator import validate

from tests.support import build_minimal_monorepo, check, write

MONOREPO = Path(__file__).resolve().parents[1] / "monorepo"


def test_report_ok_true():
    assert validate(MONOREPO).ok is True


def test_report_has_all_checks():
    ids = {item.id for item in validate(MONOREPO).checks}

    assert {
        "root_claude_md_exists",
        "rules_dir_exists",
        "commands_dir_exists",
        "skills_dir_exists",
    } <= ids


def test_report_render_starts_with_ok():
    assert validate(MONOREPO).render().startswith("OK")


def test_report_counts():
    report = validate(MONOREPO)

    assert report.failed_count == 0
    assert report.passed_count == len(report.checks)


def test_duplicate_rule_detection(tmp_path):
    build_minimal_monorepo(tmp_path)
    write(
        tmp_path / ".claude" / "rules" / "second.md",
        '---\npaths:\n  - "apps/api/**"\n---\n# duplicate\n',
    )

    report = validate(tmp_path)

    assert check(report, "rules_unique").passed is False


def test_missing_root_claude_fails(tmp_path):
    build_minimal_monorepo(tmp_path)
    (tmp_path / "CLAUDE.md").unlink()

    report = validate(tmp_path)

    assert check(report, "root_claude_md_exists").passed is False
    assert report.ok is False


def test_invalid_skill_without_fork_fails(tmp_path):
    build_minimal_monorepo(tmp_path)
    write(
        tmp_path / ".claude" / "skills" / "incident-triage" / "SKILL.md",
        "---\n"
        "name: incident-triage\n"
        "description: Triage incidents\n"
        "agent: general-purpose\n"
        "---\n"
        "Triage steps.\n",
    )

    report = validate(tmp_path)

    assert check(report, "skill_context_fork:incident-triage").passed is False
    assert report.ok is False
