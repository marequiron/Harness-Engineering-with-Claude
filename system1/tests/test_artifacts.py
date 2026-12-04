"""Artifact writer tests."""

from __future__ import annotations

import json

from claims_intake.artifacts import RunArtifacts, _safe_name
from claims_intake.models import CaseOutcome


def _results():
    trace = [{"step": 1, "stop_reason": "tool_use"}]
    return [
        (
            CaseOutcome(
                case_id="C-1",
                action="route",
                queue="claims_medical",
                steps=2,
                stop_reason="end_turn",
                tokens=120,
            ),
            trace,
        ),
        (
            CaseOutcome(
                case_id="C-2",
                action="escalate",
                reason="missing_documentation",
                steps=3,
                stop_reason="end_turn",
                tokens=90,
            ),
            trace,
        ),
    ]


def test_write_creates_traces_summary_queues_escalations(tmp_path):
    run_dir = tmp_path / "run"

    RunArtifacts(run_dir).write(_results())

    assert (run_dir / "summary.md").exists()
    assert (run_dir / "traces" / "C-1.jsonl").exists()
    assert (run_dir / "traces" / "C-2.jsonl").exists()
    assert (run_dir / "queues" / "claims_medical.jsonl").exists()
    assert (run_dir / "escalations.jsonl").exists()


def test_summary_contains_case_table_and_counts(tmp_path):
    run_dir = tmp_path / "run"

    counts = RunArtifacts(run_dir).write(_results())
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")

    assert counts == {"cases": 2, "routed": 1, "escalated": 1}
    assert "- Cases: 2" in summary
    assert "- Routed: 1" in summary
    assert "- Escalated: 1" in summary
    assert "| C-1 | route | claims_medical |" in summary


def test_queue_files_match_outcomes(tmp_path):
    run_dir = tmp_path / "run"

    RunArtifacts(run_dir).write(_results())
    records = [
        json.loads(line)
        for line in (run_dir / "queues" / "claims_medical.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]

    assert len(records) == 1
    assert records[0]["case_id"] == "C-1"
    assert records[0]["queue"] == "claims_medical"


def test_escalations_file_matches_outcomes(tmp_path):
    run_dir = tmp_path / "run"

    RunArtifacts(run_dir).write(_results())
    records = [
        json.loads(line)
        for line in (run_dir / "escalations.jsonl").read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 1
    assert records[0]["case_id"] == "C-2"
    assert records[0]["reason"] == "missing_documentation"


def test_safe_name_replaces_unsafe_characters():
    assert _safe_name("claims/medical queue") == "claims_medical_queue"
    assert _safe_name("C-1.alpha") == "C-1.alpha"
    assert _safe_name("") == "unnamed"
