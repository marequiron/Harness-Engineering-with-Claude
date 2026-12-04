"""CLI entry-point tests."""

from __future__ import annotations

from claims_intake import run


def test_cli_all_runs_every_case_and_exits_zero(tmp_path, capsys):
    exit_code = run.main(["--all", "--runs-dir", str(tmp_path), "--run-id", "cli-all"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "cases: 6 routed: 3 escalated: 3" in output
    assert (tmp_path / "cli-all" / "summary.md").exists()
    assert len(list((tmp_path / "cli-all" / "traces").glob("*.jsonl"))) == 6


def test_cli_case_filter_runs_only_named_case(tmp_path):
    exit_code = run.main(
        [
            "--case",
            "CLM-1001",
            "--runs-dir",
            str(tmp_path),
            "--run-id",
            "cli-one",
        ]
    )

    assert exit_code == 0
    traces = list((tmp_path / "cli-one" / "traces").glob("*.jsonl"))
    assert [path.stem for path in traces] == ["CLM-1001"]


def test_cli_unknown_case_exits_one(tmp_path, capsys):
    exit_code = run.main(
        [
            "--case",
            "CLM-DOES-NOT-EXIST",
            "--runs-dir",
            str(tmp_path),
            "--run-id",
            "cli-bad",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "unknown case" in captured.err
