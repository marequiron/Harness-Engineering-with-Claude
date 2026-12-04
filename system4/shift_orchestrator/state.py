"""Tiered state: compact hot state, a durable checkpoint and a scratchpad.

Hot state is the only thing a fresh shift session receives besides the SQL
pre-filtered rows. It is intentionally small so it fits comfortably in a prompt
and stays well under the 5 KB budget.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

STATE_VERSION = 1

# A shift session that has not sent a heartbeat within this window is stale and
# must be replaced with a fresh session rather than resumed.
STALENESS_THRESHOLD_SECONDS = 300


def is_stale(
    last_heartbeat: datetime,
    now: datetime | None = None,
    threshold: int = STALENESS_THRESHOLD_SECONDS,
) -> bool:
    now = now or datetime.now(last_heartbeat.tzinfo)
    return (now - last_heartbeat).total_seconds() > threshold


@dataclass
class HotState:
    """The compact summary carried between fresh shift sessions."""

    shift: str
    cursor: str
    processed: int
    counts: dict[str, int] = field(default_factory=dict)
    critical_open: int = 0
    version: int = STATE_VERSION

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"), sort_keys=True)

    def size_bytes(self) -> int:
        return len(self.to_json().encode("utf-8"))

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json() + "\n", encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path) -> "HotState":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            shift=payload["shift"],
            cursor=payload["cursor"],
            processed=payload["processed"],
            counts=dict(payload.get("counts", {})),
            critical_open=payload.get("critical_open", 0),
            version=payload.get("version", STATE_VERSION),
        )


@dataclass
class Checkpoint:
    """Durable progress so a crashed shift can resume without replay."""

    shift: str
    since: str
    until: str
    cursor: str
    processed_ids: list[str] = field(default_factory=list)
    processed: int = 0
    counts: dict[str, int] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"), sort_keys=True)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json() + "\n", encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path) -> "Checkpoint":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            shift=payload["shift"],
            since=payload["since"],
            until=payload["until"],
            cursor=payload["cursor"],
            processed_ids=list(payload.get("processed_ids", [])),
            processed=payload.get("processed", 0),
            counts=dict(payload.get("counts", {})),
        )


def append_scratchpad(path: str | Path, line: str) -> Path:
    """Append exactly one line to the shift scratchpad."""

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(line.rstrip("\n") + "\n")
    return path
