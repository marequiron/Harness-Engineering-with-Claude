"""Write compression budget, per-question evaluation and a human report."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_artifacts(
    run_dir: Path,
    *,
    raw_tokens: int,
    compressed_tokens: int,
    control_tokens: int,
    full_context: str,
    control_context: str,
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    full_score = sum(1 for record in records if record["full_correct"])
    control_score = sum(1 for record in records if record["control_correct"])
    reduction_pct = round((1 - compressed_tokens / raw_tokens) * 100, 2) if raw_tokens else 0.0
    passed = compressed_tokens < raw_tokens * 0.5
    budget = {
        "raw_tokens": raw_tokens,
        "compressed_tokens": compressed_tokens,
        "control_tokens": control_tokens,
        "reduction_pct": reduction_pct,
        "target_pct": 50,
        "passed": passed,
        "full_score": full_score,
        "total_questions": len(records),
        "control_score": control_score,
        "strategy": "position-aware issue summary",
    }

    (run_dir / "budget.json").write_text(
        json.dumps(budget, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (run_dir / "eval.jsonl").open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    (run_dir / "compressed.md").write_text(full_context, encoding="utf-8")
    (run_dir / "control.md").write_text(control_context, encoding="utf-8")

    lines = [
        f"# Context strategy run {run_dir.name}",
        "",
        f"- Raw tokens: {raw_tokens}",
        f"- Compressed tokens: {compressed_tokens}",
        f"- Reduction: {reduction_pct}% (target >= 50%)",
        f"- Full score: {full_score}/{len(records)}",
        f"- Control score: {control_score}/{len(records)}",
        "",
        "| Question | Full | Control | Full answer |",
        "| --- | --- | --- | --- |",
    ]
    for record in records:
        lines.append(
            f"| {record['id']} | {'PASS' if record['full_correct'] else 'FAIL'} | "
            f"{'PASS' if record['control_correct'] else 'FAIL'} | "
            f"{record['full_answer'] or ''} |"
        )
    lines.append("")
    (run_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return budget
