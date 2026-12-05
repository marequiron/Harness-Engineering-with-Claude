"""Checks for the CLAUDE.md hierarchy, rules and commands."""

from __future__ import annotations

from pathlib import Path

from team_config.validator import validate

from tests.support import check

MONOREPO = Path(__file__).resolve().parents[1] / "monorepo"


def test_root_claude_md_exists_check_passes():
    assert check(validate(MONOREPO), "root_claude_md_exists").passed


def test_root_claude_md_sections_check_passes():
    report = validate(MONOREPO)

    assert check(report, "root_claude_md_title").passed
    assert check(report, "root_claude_md_surfaces").passed
    assert check(report, "root_claude_md_commands").passed


def test_package_claude_md_checks_pass():
    report = validate(MONOREPO)

    for rel in ("apps/api", "apps/web", "packages/ui"):
        assert check(report, f"package_claude_md:{rel}").passed


def test_package_claude_md_imports_root():
    report = validate(MONOREPO)

    for rel in ("apps/api", "apps/web", "packages/shared", "packages/ui"):
        result = check(report, f"package_imports_root:{rel}")
        assert result.passed
        assert result.detail.startswith("@../../CLAUDE.md")


def test_rules_directory_present():
    assert check(validate(MONOREPO), "rules_dir_exists").passed


def test_each_rule_has_paths():
    report = validate(MONOREPO)

    for name in ("api-error-handling", "web-accessibility", "testing"):
        assert check(report, f"rule_paths:{name}").passed


def test_each_rule_glob_matches_files():
    report = validate(MONOREPO)

    for name in ("api-error-handling", "web-accessibility", "testing"):
        assert check(report, f"rule_glob:{name}").passed


def test_each_rule_has_body():
    report = validate(MONOREPO)

    for name in ("api-error-handling", "web-accessibility", "testing"):
        assert check(report, f"rule_body:{name}").passed


def test_commands_present():
    report = validate(MONOREPO)

    assert check(report, "commands_dir_exists").passed
    assert check(report, "command_frontmatter:review").passed


def test_command_frontmatter_and_body():
    report = validate(MONOREPO)

    assert check(report, "command_body:review").passed
    assert check(report, "command_name:review").passed
