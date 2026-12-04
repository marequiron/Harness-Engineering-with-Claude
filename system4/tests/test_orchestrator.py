"""Shift processing, crash recovery, replay and fork tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from shift_orchestrator.db import fetch_window, shift_end
from shift_orchestrator.orchestrator import SimulatedCrash
from shift_orchestrator.state import STALENESS_THRESHOLD_SECONDS, Checkpoint

from tests.support import make_orchestrator


def _run_all(tmp_path):
    orchestrator = make_orchestrator(tmp_path)
    results = [orchestrator.run_shift(shift) for shift in ("A", "B", "C")]
    return orchestrator, results


def test_run_shift_a_processes_18(tmp_path):
    orchestrator = make_orchestrator(tmp_path)

    result = orchestrator.run_shift("A")
    orchestrator.close()

    assert result.new_defects == 18
    assert result.processed_now == 18
    assert result.removed_by_prefilter == 0


def test_run_shift_b_processes_18(tmp_path):
    orchestrator = make_orchestrator(tmp_path)
    orchestrator.run_shift("A")

    result = orchestrator.run_shift("B")
    orchestrator.close()

    assert result.new_defects == 18
    assert result.removed_by_prefilter == 18


def test_run_shift_c_processes_17(tmp_path):
    orchestrator, results = _run_all(tmp_path)
    orchestrator.close()

    assert results[2].new_defects == 17
    assert results[2].removed_by_prefilter == 36
    assert results[2].critical == 2


def test_fresh_session_gets_only_new_rows(tmp_path):
    orchestrator = make_orchestrator(tmp_path, since=shift_end("B").isoformat())

    result = orchestrator.run_shift("C")
    orchestrator.close()

    assert result.new_defects == 17
    assert result.removed_by_prefilter == 36


def test_cursor_advances_after_shift(tmp_path):
    orchestrator = make_orchestrator(tmp_path)

    orchestrator.run_shift("A")

    assert orchestrator.cursor == shift_end("A").isoformat()

    now = datetime.now(timezone.utc)
    orchestrator.last_heartbeat = (
        now - timedelta(seconds=STALENESS_THRESHOLD_SECONDS + 1)
    ).isoformat()
    assert orchestrator.needs_new_session(now) is True

    orchestrator.heartbeat(now)
    assert orchestrator.needs_new_session(now) is False
    orchestrator.close()


def test_crash_after_writes_checkpoint(tmp_path):
    orchestrator = make_orchestrator(tmp_path, since=shift_end("B").isoformat())

    with pytest.raises(SimulatedCrash):
        orchestrator.run_shift("C", crash_after=7)

    checkpoint = Checkpoint.load(tmp_path / "out" / "checkpoint.json")
    orchestrator.close()

    assert checkpoint.processed == 7
    assert len(checkpoint.processed_ids) == 7


def test_resume_processes_remaining_without_duplicates(tmp_path):
    orchestrator = make_orchestrator(tmp_path, since=shift_end("B").isoformat())
    with pytest.raises(SimulatedCrash):
        orchestrator.run_shift("C", crash_after=7)

    result = orchestrator.resume_shift()
    orchestrator.close()

    assert result.resumed is True
    assert result.resumed_from == 7
    assert result.processed_now == 10
    assert result.total_processed == 17
    assert len(orchestrator.processed_ids) == len(set(orchestrator.processed_ids)) == 17


def test_full_replay_is_idempotent(tmp_path):
    orchestrator = make_orchestrator(tmp_path)
    for shift in ("A", "B", "C"):
        orchestrator.run_shift(shift)

    replay = orchestrator.run_shift("C")
    orchestrator.close()

    assert replay.new_defects == 0
    assert replay.processed_now == 0
    assert replay.total_processed == 53


def test_fork_investigation_does_not_write_back(tmp_path):
    orchestrator, _ = _run_all(tmp_path)
    rows = fetch_window(
        orchestrator.conn, shift_end("B").isoformat(), shift_end("C").isoformat()
    )
    state_path = tmp_path / "out" / "hot_state.json"
    before_state = state_path.read_text(encoding="utf-8")
    before_counts = dict(orchestrator.counts)

    investigations = orchestrator.fork_investigations(rows)
    orchestrator.close()

    assert investigations
    assert all(investigation.wrote_back is False for investigation in investigations)
    assert orchestrator.counts == before_counts
    assert state_path.read_text(encoding="utf-8") == before_state


def test_fork_investigation_report_mentions_defect(tmp_path):
    orchestrator, _ = _run_all(tmp_path)
    rows = fetch_window(
        orchestrator.conn, shift_end("B").isoformat(), shift_end("C").isoformat()
    )

    investigations = orchestrator.fork_investigations(rows)
    orchestrator.close()

    report = investigations[0].report
    assert investigations[0].defect_id in report
    assert "read-only" in report.lower()
