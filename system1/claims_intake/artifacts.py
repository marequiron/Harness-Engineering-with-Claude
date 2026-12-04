"""Run artifacts for the claims intake loop."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .models import CaseOutcome


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


class RunArtifacts:
    """Writes summary, traces, queues, and escalations for one run."""

    def __init__(self, run_dir: Path):
        self.run_dir = Path(run_dir)

    def write(
        self,
        results: Iterable[tuple[CaseOutcome, list[dict[str, Any]]]],
    ) -> dict[str, int]:
        results = list(results)
        traces_dir = self.run_dir / "traces"
        queues_dir = self.run_dir / "queues"
        traces_dir.mkdir(parents=True, exist_ok=True)
        queues_dir.mkdir(parents=True, exist_ok=True)

        queues: dict[str, list[dict[str, Any]]] = {}
        escalations: list[dict[str, Any]] = []

        for outcome, trace in results:
            trace_path = traces_dir / f"{_safe_name(outcome.case_id)}.jsonl"
            with trace_path.open("w", encoding="utf-8") as handle:
                for entry in trace:
                    handle.write(json.dumps(entry, sort_keys=True) + "\n")

            record = {
                "case_id": outcome.case_id,
                "action": outcome.action,
                "queue": outcome.queue,
                "reason": outcome.reason,
                "steps": outcome.steps,
                "stop_reason": outcome.stop_reason,
                "tokens": outcome.tokens,
            }
            if outcome.action == "route" and outcome.queue:
                queues.setdefault(outcome.queue, []).append(record)
            else:
                escalations.append(record)

        for queue, records in sorted(queues.items()):
            queue_path = queues_dir / f"{_safe_name(queue)}.jsonl"
            with queue_path.open("w", encoding="utf-8") as handle:
                for record in records:
                    handle.write(json.dumps(record, sort_keys=True) + "\n")

        with (self.run_dir / "escalations.jsonl").open("w", encoding="utf-8") as handle:
            for record in escalations:
                handle.write(json.dumps(record, sort_keys=True) + "\n")

        counts = {
            "cases": len(results),
            "routed": sum(1 for outcome, _ in results if outcome.action == "route"),
            "escalated": sum(
                1 for outcome, _ in results if outcome.action == "escalate"
            ),
        }
        self._write_summary(results, counts)
        return counts

    def _write_summary(
        self,
        results: list[tuple[CaseOutcome, list[dict[str, Any]]]],
        counts: dict[str, int],
    ) -> None:
        lines = [
            f"# Claims intake run {self.run_dir.name}",
            "",
            f"- Cases: {counts['cases']}",
            f"- Routed: {counts['routed']}",
            f"- Escalated: {counts['escalated']}",
            "",
            "| Case | Action | Queue / Reason | Steps | Stop reason | Tokens |",
            "| --- | --- | --- | ---: | --- | ---: |",
        ]
        for outcome, _ in results:
            destination = outcome.queue if outcome.action == "route" else outcome.reason
            lines.append(
                f"| {outcome.case_id} | {outcome.action} | {destination or ''} | "
                f"{outcome.steps} | {outcome.stop_reason or ''} | {outcome.tokens} |"
            )
        lines.append("")
        (self.run_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def _safe_name(value: str) -> str:
    cleaned = "".join(
        char if char.isalnum() or char in "-_." else "_" for char in value
    )
    return cleaned or "unnamed"
