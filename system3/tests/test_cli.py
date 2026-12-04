"""CLI tests for the validator."""

from __future__ import annotations

from pathlib import Path

from team_config import run

MONOREPO = Path(__file__).resolve().parents[1] / "monorepo"


def test_cli_check_ok_exit_zero():
    assert run.main(["--check", str(MONOREPO)]) == 0


def test_cli_prints_ok(capsys):
    assert run.main(["--check", str(MONOREPO)]) == 0

    assert "OK" in capsys.readouterr().out


def test_cli_missing_root_exit_one(tmp_path):
    assert run.main(["--check", str(tmp_path)]) == 1


def test_cli_prints_fail(tmp_path, capsys):
    run.main(["--check", str(tmp_path)])

    assert "FAIL" in capsys.readouterr().out


def test_cli_verbose_lists_checks(capsys):
    assert run.main(["--check", str(MONOREPO), "--verbose"]) == 0

    output = capsys.readouterr().out
    assert "root_claude_md_exists" in output
    assert "skill_context_fork:incident-triage" in output
