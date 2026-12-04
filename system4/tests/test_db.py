"""SQLite fixture and pre-filter tests."""

from __future__ import annotations

from collections import Counter

from shift_orchestrator.db import (
    all_rows,
    connect,
    count_defects,
    fetch_window,
    init_schema,
    row_to_dict,
    seed,
    seed_rows,
    shift_end,
    shift_start,
)


def _seeded(tmp_path):
    connection = connect(tmp_path / "defects.db")
    init_schema(connection)
    seed(connection)
    return connection


def test_init_schema_creates_defects_table(tmp_path):
    connection = _seeded(tmp_path)

    names = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    assert "defects" in names


def test_seed_is_deterministic():
    assert seed_rows() == seed_rows()


def test_seed_counts_per_shift(tmp_path):
    connection = _seeded(tmp_path)
    counts = Counter(row["shift"] for row in all_rows(connection))

    assert counts == {"A": 18, "B": 18, "C": 17}


def test_total_defects_is_53(tmp_path):
    connection = _seeded(tmp_path)

    assert count_defects(connection) == 53
    assert len(seed_rows()) == 53


def test_prefilter_returns_only_shift_c(tmp_path):
    connection = _seeded(tmp_path)

    window = fetch_window(
        connection, shift_end("B").isoformat(), shift_end("C").isoformat()
    )

    assert len(window) == 17
    assert {row["shift"] for row in window} == {"C"}


def test_prefilter_removed_history(tmp_path):
    connection = _seeded(tmp_path)
    window = fetch_window(
        connection, shift_end("B").isoformat(), shift_end("C").isoformat()
    )

    assert count_defects(connection) - len(window) == 36


def test_prefilter_respects_upper_bound(tmp_path):
    connection = _seeded(tmp_path)

    shift_a = fetch_window(
        connection, shift_start("A").isoformat(), shift_end("A").isoformat()
    )
    empty = fetch_window(
        connection, shift_end("C").isoformat(), shift_end("C").isoformat()
    )

    assert len(shift_a) == 18
    assert empty == []


def test_prefilter_ordered_by_created_at(tmp_path):
    connection = _seeded(tmp_path)
    window = fetch_window(
        connection, shift_end("B").isoformat(), shift_end("C").isoformat()
    )
    timestamps = [row["created_at"] for row in window]

    assert timestamps == sorted(timestamps)


def test_row_dict_has_expected_fields(tmp_path):
    connection = _seeded(tmp_path)
    row = connection.execute("SELECT * FROM defects LIMIT 1").fetchone()

    assert set(row_to_dict(row)) == {
        "id",
        "shift",
        "surface",
        "severity",
        "status",
        "created_at",
        "summary",
    }
