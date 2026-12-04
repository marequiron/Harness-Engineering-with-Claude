"""CLI: python -m team_config.run --check monorepo."""

from __future__ import annotations

import argparse
from pathlib import Path

from .validator import validate

DEFAULT_ROOT = Path(__file__).resolve().parents[1] / "monorepo"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m team_config.run",
        description="Validate the Claude Code monorepo configuration.",
    )
    parser.add_argument(
        "--check",
        type=Path,
        default=DEFAULT_ROOT,
        help="monorepo root holding CLAUDE.md and .claude/",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="print every check instead of a single status line",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = validate(args.check)
    if args.verbose or not report.ok:
        print(report.render())
    else:
        print("OK")
    return 0 if report.ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
