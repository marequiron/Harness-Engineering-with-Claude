"""The Layer 3 orchestrator.

Each shift is a fresh session. The orchestrator gives the session only the hot
state plus the rows that survived the SQL pre-filter, checkpoints after every
row so a crash can resume, and forks read-only investigations that never write
back into the shared state.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .db import (
    all_rows,
    connect,
    count_before,
    fetch_window,
    init_schema,
    seed,
    shift_end,
    shift_start,
)
from .state import (
    STALENESS_THRESHOLD_SECONDS,
    Checkpoint,
    HotState,
    append_scratchpad,
    is_stale,
)


class SimulatedCrash(RuntimeError):
    """Raised by the crash-injection path to prove checkpoint recovery."""


@dataclass
class ShiftResult:
    shift: str
    new_defects: int
    processed_now: int
    total_processed: int
    removed_by_prefilter: int
    critical: int
    resumed: bool = False
    resumed_from: int = 0


@dataclass
class Investigation:
    """A forked, read-only investigation of one critical defect."""

    defect_id: str
    related_ids: list[str]
    report: str
    wrote_back: bool = False


def fork_investigation(
    row: dict[str, Any], related: Iterable[dict[str, Any]]
) -> Investigation:
    related_rows = [item for item in related if item["id"] != row["id"]]
    related_ids = [item["id"] for item in related_rows]
    lines = [
        f"# Investigation {row['id']}",
        "",
        f"- shift: {row['shift']}",
        f"- surface: {row['surface']}",
        f"- severity: {row['severity']}",
        f"- created_at: {row['created_at']}",
        f"- summary: {row['summary']}",
        "",
        "## Related rows (read-only snapshot)",
    ]
    lines.extend(
        f"- {item['id']} {item['severity']} {item['summary']}" for item in related_rows
    )
    lines.extend(["", "## Write-back", "None. This fork is read-only."])
    return Investigation(
        defect_id=row["id"],
        related_ids=related_ids,
        report="\n".join(lines) + "\n",
        wrote_back=False,
    )


class ShiftOrchestrator:
    def __init__(
        self,
        db_path: str | Path,
        out_dir: str | Path,
        since: str | None = None,
    ):
        self.db_path = Path(db_path)
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.conn = connect(self.db_path)
        init_schema(self.conn)
        self.cursor = since
        self.processed_ids: list[str] = []
        self._processed: set[str] = set()
        self.counts: dict[str, int] = {}
        self.total_processed = 0
        self.last_heartbeat: str | None = None

    def close(self) -> None:
        self.conn.close()

    # -- session liveness ----------------------------------------------
    def heartbeat(self, now: datetime | None = None) -> str:
        now = now or datetime.now(timezone.utc)
        self.last_heartbeat = now.isoformat()
        return self.last_heartbeat

    def needs_new_session(self, now: datetime | None = None) -> bool:
        """A stale or never-started session must be replaced, not resumed."""

        if self.last_heartbeat is None:
            return True
        return is_stale(datetime.fromisoformat(self.last_heartbeat), now)

    # -- processing -----------------------------------------------------
    def _process(self, row: dict[str, Any], meta: dict[str, str]) -> None:
        if row["id"] in self._processed:
            return
        self._processed.add(row["id"])
        self.processed_ids.append(row["id"])
        self.total_processed += 1
        severity = row["severity"]
        self.counts[severity] = self.counts.get(severity, 0) + 1
        Checkpoint(
            shift=meta["shift"],
            since=meta["since"],
            until=meta["until"],
            cursor=row["created_at"],
            processed_ids=list(self.processed_ids),
            processed=self.total_processed,
            counts=dict(self.counts),
        ).save(self.out_dir / "checkpoint.json")

    def run_shift(
        self,
        shift: str,
        since: str | None = None,
        crash_after: int | None = None,
    ) -> ShiftResult:
        since = since or self.cursor or shift_start(shift).isoformat()
        until = shift_end(shift).isoformat()

        window = fetch_window(self.conn, since, until)
        removed = count_before(self.conn, since)
        critical = sum(1 for row in window if row["severity"] == "critical")
        pending = [row for row in window if row["id"] not in self._processed]

        processed_now = 0
        for row in pending:
            self._process(row, {"shift": shift, "since": since, "until": until})
            processed_now += 1
            if crash_after is not None and processed_now >= crash_after:
                raise SimulatedCrash(
                    f"simulated crash after {processed_now} rows in shift {shift}"
                )

        self.cursor = until
        self.heartbeat()
        HotState(
            shift=shift,
            cursor=until,
            processed=self.total_processed,
            counts=dict(self.counts),
            critical_open=self.counts.get("critical", 0),
        ).save(self.out_dir / "hot_state.json")
        Checkpoint(
            shift=shift,
            since=since,
            until=until,
            cursor=until,
            processed_ids=list(self.processed_ids),
            processed=self.total_processed,
            counts=dict(self.counts),
        ).save(self.out_dir / "checkpoint.json")
        append_scratchpad(
            self.out_dir / "scratchpad.md",
            f"- shift {shift}: {len(window)} new defects, {critical} critical",
        )
        return ShiftResult(
            shift=shift,
            new_defects=len(window),
            processed_now=processed_now,
            total_processed=self.total_processed,
            removed_by_prefilter=removed,
            critical=critical,
        )

    def resume_shift(self) -> ShiftResult:
        """Resume the interrupted shift from its checkpoint, skipping seen rows."""

        checkpoint = Checkpoint.load(self.out_dir / "checkpoint.json")
        self._processed = set(checkpoint.processed_ids)
        self.processed_ids = list(checkpoint.processed_ids)
        self.counts = dict(checkpoint.counts)
        self.total_processed = checkpoint.processed
        self.cursor = checkpoint.since
        result = self.run_shift(checkpoint.shift, since=checkpoint.since)
        result.resumed = True
        result.resumed_from = len(checkpoint.processed_ids)
        return result

    # -- forked investigation ------------------------------------------
    def fork_investigations(
        self, rows: Iterable[dict[str, Any]]
    ) -> list[Investigation]:
        rows = list(rows)
        investigations: list[Investigation] = []
        for row in rows:
            if row["severity"] != "critical":
                continue
            related = [item for item in rows if item["surface"] == row["surface"]]
            investigation = fork_investigation(row, related)
            path = self.out_dir / "investigations" / f"{row['id']}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(investigation.report, encoding="utf-8")
            investigations.append(investigation)
        return investigations

    # -- reporting ------------------------------------------------------
    def raw_payload(self) -> list[dict[str, Any]]:
        return all_rows(self.conn)
