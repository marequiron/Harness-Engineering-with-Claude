"""CLI entry point: python -m claims_intake.run --all."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .agent import run_case
from .artifacts import RunArtifacts, new_run_id
from .models import Case
from .provider import case_from_dict

DEFAULT_DATA = Path(__file__).with_name("data") / "cases.jsonl"


def load_cases(path: Path) -> list[Case]:
    cases: list[Case] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                cases.append(case_from_dict(json.loads(line)))
            except Exception as exc:  # noqa: BLE001 - surface fixture problems clearly
                raise ValueError(f"{path}:{line_number}: {exc}") from exc
    return cases


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m claims_intake.run",
        description="Run the claims intake agent over recorded cases.",
    )
    parser.add_argument("--all", action="store_true", help="run every case")
    parser.add_argument(
        "--case",
        action="append",
        default=[],
        metavar="CASE_ID",
        help="run only the named case (repeatable)",
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--runs-dir", type=Path, default=Path("runs"))
    parser.add_argument("--run-id", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.all and not args.case:
        parser.error("choose --all or at least one --case")

    try:
        cases = load_cases(args.data)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.case:
        wanted = set(args.case)
        cases = [case for case in cases if case.case_id in wanted]
        missing = wanted - {case.case_id for case in cases}
        if missing:
            print(f"error: unknown case(s): {', '.join(sorted(missing))}", file=sys.stderr)
            return 1

    if not cases:
        print("error: no cases to run", file=sys.stderr)
        return 1

    run_id = args.run_id or new_run_id()
    run_dir = args.runs_dir / run_id
    results = [run_case(case) for case in cases]
    counts = RunArtifacts(run_dir).write(results)

    print(f"run: {run_dir}")
    print(f"cases: {counts['cases']} routed: {counts['routed']} escalated: {counts['escalated']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
