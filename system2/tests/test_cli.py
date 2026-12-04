"""CLI and artifact tests."""

from __future__ import annotations

import json

from retail_context import run


def test_cli_all_exits_zero_and_writes_artifacts(tmp_path):
    exit_code = run.main(["--all", "--runs-dir", str(tmp_path), "--run-id", "cli"])

    run_dir = tmp_path / "cli"
    assert exit_code == 0
    for name in ("budget.json", "eval.jsonl", "report.md", "compressed.md", "control.md"):
        assert (run_dir / name).exists()


def test_budget_json_passes_and_reduces_over_half(tmp_path):
    run.main(["--all", "--runs-dir", str(tmp_path), "--run-id", "cli"])
    budget = json.loads((tmp_path / "cli" / "budget.json").read_text(encoding="utf-8"))

    assert budget["passed"] is True
    assert budget["compressed_tokens"] < budget["raw_tokens"] * 0.5
    assert budget["reduction_pct"] > 50
    assert budget["full_score"] == 6


def test_eval_jsonl_has_six_records_and_control_gap(tmp_path):
    run.main(["--all", "--runs-dir", str(tmp_path), "--run-id", "cli"])
    records = [
        json.loads(line)
        for line in (tmp_path / "cli" / "eval.jsonl").read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 6
    assert sum(record["full_correct"] for record in records) == 6
    assert sum(record["control_correct"] for record in records) < 6
