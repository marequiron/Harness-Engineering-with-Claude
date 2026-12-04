"""CLI: python -m retail_context.run --all."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .artifacts import write_artifacts
from .compress import build_compressed_context, control_context
from .extract import load_conversation, load_questions
from .qa import evaluate
from .tokens import count_tokens

DATA_DIR = Path(__file__).with_name("data")
DEFAULT_DATA = DATA_DIR / "conversation.json"
DEFAULT_QUESTIONS = DATA_DIR / "eval_questions.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m retail_context.run",
        description="Compress a long support transcript and evaluate answerability.",
    )
    parser.add_argument("--all", action="store_true", help="run the full fixture")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--runs-dir", type=Path, default=Path("runs"))
    parser.add_argument("--run-id", default="run")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.all:
        parser.error("choose --all")

    conversation = load_conversation(args.data)
    questions = load_questions(args.questions)

    raw_text = "\n".join(
        f"{turn['role']}: {turn['text']}" for turn in conversation
    )
    raw_tokens = count_tokens(raw_text)
    full_context = build_compressed_context(conversation)
    compressed_tokens = count_tokens(full_context)
    baseline = control_context(conversation, compressed_tokens)
    control_tokens = count_tokens(baseline)
    records = evaluate(questions, full_context, baseline)

    run_dir = args.runs_dir / args.run_id
    budget = write_artifacts(
        run_dir,
        raw_tokens=raw_tokens,
        compressed_tokens=compressed_tokens,
        control_tokens=control_tokens,
        full_context=full_context,
        control_context=baseline,
        records=records,
    )

    print(f"run: {run_dir}")
    print(
        f"tokens: raw={raw_tokens} compressed={compressed_tokens} "
        f"reduction={budget['reduction_pct']}%"
    )
    print(
        f"eval: full={budget['full_score']}/{budget['total_questions']} "
        f"control={budget['control_score']}/{budget['total_questions']}"
    )
    ok = (
        budget["passed"]
        and budget["full_score"] >= 5
        and budget["control_score"] < budget["full_score"]
    )
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
