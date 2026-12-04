"""CLI: python -m shift_orchestrator.run --demo."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .db import all_rows, connect, fetch_window, init_schema, seed, shift_end
from .orchestrator import ShiftOrchestrator, SimulatedCrash
from .state import Checkpoint

SHIFTS = ("A", "B", "C")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m shift_orchestrator.run",
        description="Run the Layer 3 multi-shift quality monitoring demo.",
    )
    parser.add_argument("--demo", action="store_true", help="run the full fixture")
    parser.add_argument("--out", type=Path, default=Path("runs/demo"))
    parser.add_argument("--db", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.demo:
        parser.error("choose --demo")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    db_path = Path(args.db) if args.db else out / "defects.db"

    orchestrator = ShiftOrchestrator(db_path, out)
    seed(orchestrator.conn)
    results = [orchestrator.run_shift(shift) for shift in SHIFTS]

    # Crash + recovery demo on an isolated copy of the database.
    recovery_dir = out / "recovery"
    recovery_db = recovery_dir / "defects.db"
    connection = connect(recovery_db)
    init_schema(connection)
    seed(connection)
    connection.close()

    crashed = ShiftOrchestrator(
        recovery_db, recovery_dir, since=shift_end("B").isoformat()
    )
    crash_message = ""
    try:
        crashed.run_shift("C", crash_after=7)
    except SimulatedCrash as exc:
        crash_message = str(exc)

    before = Checkpoint.load(recovery_dir / "checkpoint.json")
    recovered = crashed.resume_shift()
    recovery_rows = fetch_window(
        crashed.conn, shift_end("B").isoformat(), shift_end("C").isoformat()
    )
    recovery_forks = crashed.fork_investigations(recovery_rows)
    recovery = {
        "crash": crash_message,
        "checkpoint_processed": before.processed,
        "resumed_rows": recovered.processed_now,
        "total_processed": recovered.total_processed,
        "duplicates": recovered.total_processed - len(set(crashed.processed_ids)),
        "forks": len(recovery_forks),
    }
    (recovery_dir / "recovery.json").write_text(
        json.dumps(recovery, indent=2) + "\n", encoding="utf-8"
    )

    # Forked, read-only investigations for the critical rows in shift C.
    c_rows = fetch_window(
        orchestrator.conn, shift_end("B").isoformat(), shift_end("C").isoformat()
    )
    investigations = orchestrator.fork_investigations(c_rows)

    raw = orchestrator.raw_payload()
    raw_bytes = len(
        json.dumps(raw, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    hot_path = out / "hot_state.json"
    state_bytes = hot_path.stat().st_size

    manifest = {
        "shifts": [
            {
                "shift": result.shift,
                "new_defects": result.new_defects,
                "removed_by_prefilter": result.removed_by_prefilter,
                "critical": result.critical,
            }
            for result in results
        ],
        "raw_rows": len(raw),
        "raw_bytes": raw_bytes,
        "hot_state_bytes": state_bytes,
        "recovery": recovery,
        "forks": [investigation.defect_id for investigation in investigations],
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        f"# Layer 3 run {out.name}",
        "",
        "| Shift | New defects | Removed by pre-filter | Critical |",
        "| --- | --- | --- | --- |",
    ]
    for result in results:
        lines.append(
            f"| {result.shift} | {result.new_defects} | "
            f"{result.removed_by_prefilter} | {result.critical} |"
        )
    lines.extend(
        [
            "",
            f"- Hot state: {state_bytes} bytes (raw data {raw_bytes} bytes)",
            f"- Recovery: resumed {recovered.processed_now} rows from "
            f"{recovered.resumed_from}, total {recovered.total_processed}, "
            f"duplicates {recovery['duplicates']}",
            f"- Forked investigations: {len(investigations)} (read-only)",
            "",
        ]
    )
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"shift A: {results[0].new_defects} new defects")
    print(f"shift B: {results[1].new_defects} new defects")
    print(f"shift C: {results[2].new_defects} new defects")
    print(f"prefilter removed: {results[2].removed_by_prefilter} history rows")
    print(f"state: {state_bytes} bytes vs raw {raw_bytes} bytes")
    print(
        f"recovery: resumed {recovered.processed_now} rows from "
        f"{recovered.resumed_from}, total {recovered.total_processed}"
    )
    print(f"forks: {len(investigations)}")

    orchestrator.close()
    crashed.close()

    ok = (
        results[2].new_defects == 17
        and recovered.total_processed == 17
        and recovery["duplicates"] == 0
        and len(investigations) >= 1
        and state_bytes < 5000
    )
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
