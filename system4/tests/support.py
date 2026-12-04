"""Shared builders for the orchestrator tests."""

from __future__ import annotations

from pathlib import Path

from shift_orchestrator.db import connect, init_schema, seed
from shift_orchestrator.orchestrator import ShiftOrchestrator


def make_orchestrator(
    tmp_path: Path, since: str | None = None
) -> ShiftOrchestrator:
    db_path = tmp_path / "defects.db"
    connection = connect(db_path)
    init_schema(connection)
    seed(connection)
    connection.close()
    return ShiftOrchestrator(db_path, tmp_path / "out", since=since)
