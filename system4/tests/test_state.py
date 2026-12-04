"""Tiered state tests: hot state, checkpoint and scratchpad."""

from __future__ import annotations

import json

from shift_orchestrator.state import Checkpoint, HotState, append_scratchpad

from tests.support import make_orchestrator


def test_hot_state_roundtrip(tmp_path):
    state = HotState(
        shift="C",
        cursor="2026-03-02T06:00:00+00:00",
        processed=53,
        counts={"critical": 2, "high": 3},
        critical_open=2,
    )
    path = state.save(tmp_path / "hot_state.json")

    assert HotState.load(path) == state


def test_hot_state_under_5000_bytes(tmp_path):
    state = HotState(
        shift="C",
        cursor="2026-03-02T06:00:00+00:00",
        processed=53,
        counts={"critical": 7, "high": 9, "medium": 12, "low": 25},
        critical_open=7,
    )
    path = state.save(tmp_path / "hot_state.json")

    assert path.stat().st_size < 5000


def test_hot_state_is_compact():
    state = HotState(shift="C", cursor="2026-03-02T06:00:00+00:00", processed=53)

    assert " " not in state.to_json()


def test_checkpoint_roundtrip(tmp_path):
    checkpoint = Checkpoint(
        shift="C",
        since="2026-03-01T22:00:00+00:00",
        until="2026-03-02T06:00:00+00:00",
        cursor="2026-03-02T01:10:00+00:00",
        processed_ids=["DEF-0037", "DEF-0038"],
        processed=2,
        counts={"high": 1, "medium": 1},
    )
    path = checkpoint.save(tmp_path / "checkpoint.json")

    assert Checkpoint.load(path) == checkpoint


def test_checkpoint_tracks_processed_ids(tmp_path):
    checkpoint = Checkpoint(
        shift="C",
        since="a",
        until="b",
        cursor="c",
        processed_ids=["DEF-0037", "DEF-0038", "DEF-0039"],
        processed=3,
    )
    path = checkpoint.save(tmp_path / "checkpoint.json")
    loaded = Checkpoint.load(path)

    assert loaded.processed_ids == ["DEF-0037", "DEF-0038", "DEF-0039"]
    assert loaded.processed == 3


def test_append_scratchpad_single_line(tmp_path):
    path = append_scratchpad(
        tmp_path / "scratchpad.md", "- shift C: 17 new defects, 2 critical"
    )

    assert path.read_text(encoding="utf-8").splitlines() == [
        "- shift C: 17 new defects, 2 critical"
    ]


def test_append_scratchpad_multiple_lines(tmp_path):
    path = tmp_path / "scratchpad.md"
    append_scratchpad(path, "- shift A: 18 new defects")
    append_scratchpad(path, "- shift B: 18 new defects")

    assert path.read_text(encoding="utf-8").splitlines() == [
        "- shift A: 18 new defects",
        "- shift B: 18 new defects",
    ]


def test_append_scratchpad_creates_parent(tmp_path):
    path = append_scratchpad(tmp_path / "nested" / "dir" / "scratchpad.md", "- line")

    assert path.exists()


def test_state_bytes_smaller_than_raw(tmp_path):
    orchestrator = make_orchestrator(tmp_path)
    for shift in ("A", "B", "C"):
        orchestrator.run_shift(shift)

    raw = orchestrator.raw_payload()
    raw_bytes = len(json.dumps(raw).encode("utf-8"))
    state_bytes = (tmp_path / "out" / "hot_state.json").stat().st_size
    orchestrator.close()

    assert state_bytes < raw_bytes
