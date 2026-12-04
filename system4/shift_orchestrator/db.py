"""SQLite store for raw quality defects.

Tier 2 of the state hierarchy is the cold store: every defect lives here and is
only ever reached through a SQL pre-filter. The orchestrator carries a compact
hot state instead of holding the raw rows in context.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BASE = datetime(2026, 3, 1, 6, 0, 0, tzinfo=timezone.utc)
SHIFT_HOURS = 8
SHIFT_ORDER = ["A", "B", "C"]
SHIFT_COUNTS = {"A": 18, "B": 18, "C": 17}
SURFACES = ["checkout", "search", "payments", "catalog", "accounts"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS defects (
    id TEXT PRIMARY KEY,
    shift TEXT NOT NULL,
    surface TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    summary TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_defects_created_at ON defects(created_at);
"""


def shift_index(shift: str) -> int:
    return SHIFT_ORDER.index(shift)


def shift_start(shift: str) -> datetime:
    return BASE + timedelta(hours=SHIFT_HOURS * shift_index(shift))


def shift_end(shift: str) -> datetime:
    return BASE + timedelta(hours=SHIFT_HOURS * (shift_index(shift) + 1))


def seed_rows() -> list[dict[str, Any]]:
    """Build the deterministic 53-defect fixture (18 + 18 + 17)."""

    rows: list[dict[str, Any]] = []
    number = 0
    for shift in SHIFT_ORDER:
        count = SHIFT_COUNTS[shift]
        start = shift_start(shift)
        for offset_index in range(count):
            number += 1
            minutes = int((offset_index + 1) * (SHIFT_HOURS * 60) / (count + 1))
            created = start + timedelta(minutes=minutes)
            if number % 7 == 0:
                severity = "critical"
            elif number % 4 == 0:
                severity = "high"
            elif number % 2 == 0:
                severity = "medium"
            else:
                severity = "low"
            surface = SURFACES[number % len(SURFACES)]
            rows.append(
                {
                    "id": f"DEF-{number:04d}",
                    "shift": shift,
                    "surface": surface,
                    "severity": severity,
                    "status": "open",
                    "created_at": created.isoformat(),
                    "summary": f"{severity} defect on {surface}",
                }
            )
    return rows


def connect(path: str | Path) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    return connection


def init_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA)
    connection.commit()


def seed(connection: sqlite3.Connection) -> int:
    rows = seed_rows()
    connection.executemany(
        "INSERT OR REPLACE INTO defects "
        "(id, shift, surface, severity, status, created_at, summary) "
        "VALUES (:id, :shift, :surface, :severity, :status, :created_at, :summary)",
        rows,
    )
    connection.commit()
    return len(rows)


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def count_defects(connection: sqlite3.Connection) -> int:
    return int(connection.execute("SELECT COUNT(*) FROM defects").fetchone()[0])


def count_before(connection: sqlite3.Connection, cutoff: str) -> int:
    """Rows the pre-filter removes because they are older than the cursor."""

    return int(
        connection.execute(
            "SELECT COUNT(*) FROM defects WHERE created_at <= ?", (cutoff,)
        ).fetchone()[0]
    )


def fetch_window(
    connection: sqlite3.Connection, since: str, until: str
) -> list[dict[str, Any]]:
    """The SQL pre-filter: only rows newer than the cursor and inside the shift."""

    cursor = connection.execute(
        "SELECT id, shift, surface, severity, status, created_at, summary "
        "FROM defects WHERE created_at > ? AND created_at <= ? "
        "ORDER BY created_at, id",
        (since, until),
    )
    return [row_to_dict(row) for row in cursor.fetchall()]


def all_rows(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    cursor = connection.execute(
        "SELECT id, shift, surface, severity, status, created_at, summary "
        "FROM defects ORDER BY created_at, id"
    )
    return [row_to_dict(row) for row in cursor.fetchall()]
