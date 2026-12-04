"""Build a position-aware compressed context from a long support transcript."""

from __future__ import annotations

from typing import Any

from .extract import extract_facts, segment_issues
from .tokens import count_tokens

OPEN_QUESTIONS = [
    "Which refunds are still pending?",
    "Which replacements are currently in transit?",
    "Which replacement parts are outstanding?",
]


def _status(facts: dict[str, Any]) -> str:
    signals = {signal.lower() for signal in facts["signals"]}
    if "awaiting the part" in signals:
        return "awaiting part"
    if "refund pending" in signals or ("refund" in signals and "pending" in signals):
        return "refund pending"
    if "in transit" in signals:
        return "replacement in transit"
    if "approved" in signals:
        return "approved"
    if "duplicate" in signals or "double charged" in signals:
        return "refund promised"
    if "new address" in signals:
        return "address updated"
    return "open"


def _render_issue(facts: dict[str, Any]) -> str:
    parts: list[str] = []
    if facts["order_ids"]:
        parts.append("orders " + ", ".join(facts["order_ids"]))
    if facts["claim_ids"]:
        parts.append("warranty claims " + ", ".join(facts["claim_ids"]))
    if facts["billing_ids"]:
        parts.append("billing cases " + ", ".join(facts["billing_ids"]))
    if facts["products"]:
        parts.append("products " + ", ".join(facts["products"]))
    if facts["amounts"]:
        parts.append("amounts " + ", ".join(facts["amounts"]))
    if facts["dates"]:
        parts.append("dates " + ", ".join(facts["dates"]))
    if facts["tracking"]:
        parts.append("tracking " + ", ".join(facts["tracking"]))
    if facts["signals"]:
        parts.append("signals " + ", ".join(facts["signals"]))
    if facts["address"]:
        parts.append("address " + facts["address"])
    parts.append("status " + _status(facts))
    return f"- [{facts['kind']}] " + "; ".join(parts)


def build_compressed_context(conversation: list[dict[str, str]]) -> str:
    """Compress a transcript into an issue map plus priority facts.

    The highest-value identifiers are placed first and open questions last so
    critical information is not stranded in the middle of a long context.
    """

    issues = segment_issues(conversation)
    facts = [extract_facts(issue) for issue in issues]

    order_ids: list[str] = []
    claim_ids: list[str] = []
    billing_ids: list[str] = []
    amounts: list[str] = []
    address_line = ""
    for item in facts:
        for value in item["order_ids"]:
            if value not in order_ids:
                order_ids.append(value)
        for value in item["claim_ids"]:
            if value not in claim_ids:
                claim_ids.append(value)
        for value in item["billing_ids"]:
            if value not in billing_ids:
                billing_ids.append(value)
        for value in item["amounts"]:
            if value not in amounts:
                amounts.append(value)
        if item["kind"] == "address" and item["address"]:
            effective = item["dates"][-1] if item["dates"] else "unknown"
            address_line = f"{item['address']}; effective {effective}"

    lines = [
        "# Compressed support context",
        "",
        "## Critical facts (placed first to survive lost-in-the-middle)",
        f"- Orders: {', '.join(order_ids)}",
        f"- Warranty claims: {', '.join(claim_ids)}",
        f"- Billing cases: {', '.join(billing_ids)}",
        f"- Amounts: {', '.join(amounts)}",
    ]
    if address_line:
        lines.append(f"- New address: {address_line}")
    lines.extend(["", "## Issue threads"])
    lines.extend(_render_issue(item) for item in facts)
    lines.extend(["", "## Open questions"])
    lines.extend(f"- {question}" for question in OPEN_QUESTIONS)
    return "\n".join(lines) + "\n"


def control_context(conversation: list[dict[str, str]], max_tokens: int) -> str:
    """Naive baseline: keep raw turns until the same token budget is exhausted."""

    kept: list[str] = []
    used = 0
    for turn in conversation:
        text = f"{turn['role']}: {turn['text']}"
        cost = count_tokens(text)
        if used + cost > max_tokens:
            break
        kept.append(text)
        used += cost
    return "\n".join(kept)
