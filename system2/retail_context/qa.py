"""Deterministic question answering and scoring over a context window."""

from __future__ import annotations

import re
from typing import Any

DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
ORDER_RE = re.compile(r"\b[A-C]-\d{4}\b")
CLAIM_RE = re.compile(r"\bW-\d{4}\b")
BILLING_RE = re.compile(r"\bBILL-\d+\b")
AMOUNT_RE = re.compile(r"\$[\d,]+\.\d{2}")
ADDRESS_RE = re.compile(
    r"\b\d{2,5}\s+[A-Z][A-Za-z]+\s+(?:Lane|Street|Avenue|Road|Drive)\b[^.;]*"
)


def _line_with(context: str, needle: str) -> str | None:
    for line in context.splitlines():
        if needle.lower() in line.lower():
            return line
    return None


def _lines_with(context: str, needle: str) -> list[str]:
    return [
        line for line in context.splitlines() if needle.lower() in line.lower()
    ]


def _first(pattern: re.Pattern[str], text: str | None) -> str | None:
    if not text:
        return None
    match = pattern.search(text)
    return match.group(0) if match else None


def answer_question(question: dict[str, Any], context: str) -> str | None:
    kind = question.get("kind")

    if kind == "refund":
        lines = _lines_with(context, "running shoes")
        for line in lines:
            order = _first(ORDER_RE, line)
            amount = _first(AMOUNT_RE, line)
            if order and amount:
                return f"{order}; refund {amount}"
        order = _first(ORDER_RE, "\n".join(lines))
        amount = _first(AMOUNT_RE, "\n".join(lines))
        if order and amount:
            return f"{order}; refund {amount}"
        return None

    if kind == "tracking":
        line = _line_with(context, "TRK-88213")
        tracking = _first(re.compile(r"\bTRK-\d+\b"), line)
        if tracking and line and "in transit" in line.lower():
            return f"{tracking}; in transit"
        return tracking

    if kind == "missing_part":
        line = _line_with(context, "power adapter")
        dates = DATE_RE.findall(line or "")
        if line and dates:
            return f"power adapter by {dates[-1]}"
        return None

    if kind == "warranty":
        line = _line_with(context, "PulseFit")
        claim = _first(CLAIM_RE, line)
        if claim and line and "approved" in line.lower():
            return f"{claim}; approved"
        return claim

    if kind == "billing":
        line = _line_with(context, "duplicate")
        amount = _first(AMOUNT_RE, line)
        case = _first(BILLING_RE, line)
        if amount and case:
            return f"{amount}; {case}"
        return None

    if kind == "address":
        line = _line_with(context, "Cedar Lane")
        address = _first(ADDRESS_RE, line)
        date = _first(DATE_RE, line)
        if address and date:
            return f"{address.strip()}; effective {date}"
        return None

    return None


def is_correct(answer: str | None, expected_contains: list[str]) -> bool:
    if not answer:
        return False
    lowered = answer.lower()
    return all(fragment.lower() in lowered for fragment in expected_contains)


def evaluate(
    questions: list[dict[str, Any]],
    full_context: str,
    baseline_context: str,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for question in questions:
        full_answer = answer_question(question, full_context)
        baseline_answer = answer_question(question, baseline_context)
        records.append(
            {
                "id": question["id"],
                "kind": question["kind"],
                "question": question["question"],
                "expected_contains": question["expected_contains"],
                "full_answer": full_answer,
                "full_correct": is_correct(full_answer, question["expected_contains"]),
                "control_answer": baseline_answer,
                "control_correct": is_correct(
                    baseline_answer, question["expected_contains"]
                ),
            }
        )
    return records
