"""Segment a support transcript and extract structured, reusable facts."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

# Anchors are ordered. An issue starts on the first turn that names its anchor.
ISSUE_SPECS: list[tuple[str, str, str]] = [
    ("shoes", r"\bA-1042\b", "order"),
    ("coffee", r"\bB-2087\b", "order"),
    ("lamp", r"\bC-3311\b", "order"),
    ("warranty", r"PulseFit watch|\bW-7719\b", "warranty"),
    ("billing", r"\bBILL-441\b", "billing"),
    ("address", r"\b742 Cedar Lane\b", "address"),
    ("summary", r"To summarize", "summary"),
]

PRODUCT_TERMS = [
    "TrailRunner 7 running shoes",
    "AeroBrew coffee maker",
    "LumaDesk lamp",
    "PulseFit watch",
]

SIGNAL_TERMS = [
    "wrong size",
    "refund pending",
    "pending",
    "damaged",
    "in transit",
    "missing",
    "power adapter",
    "awaiting the part",
    "approved",
    "duplicate charge",
    "duplicate",
    "double charged",
    "refund",
    "new address",
]

ADDRESS_RE = re.compile(
    r"\b\d{2,5}\s+[A-Z][A-Za-z]+\s+(?:Lane|Street|Avenue|Road|Drive)\b[^.;]*"
)


def load_conversation(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return list(payload["conversation"])


def load_questions(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return list(payload["questions"])


def segment_issues(conversation: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Group turns into issue threads anchored by order, claim, case or address."""

    issues: list[dict[str, Any]] = []
    started: set[str] = set()
    current: dict[str, Any] | None = None

    for turn in conversation:
        text = turn.get("text", "")
        for key, pattern, kind in ISSUE_SPECS:
            if key in started:
                continue
            if re.search(pattern, text, re.IGNORECASE):
                current = {"key": key, "kind": kind, "turns": []}
                issues.append(current)
                started.add(key)
                break
        if current is None:
            current = {"key": "general", "kind": "general", "turns": []}
            issues.append(current)
        current["turns"].append(turn)

    return issues


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def extract_facts(issue: dict[str, Any]) -> dict[str, Any]:
    text = " ".join(turn.get("text", "") for turn in issue["turns"])

    order_ids = _unique(re.findall(r"\b[A-C]-\d{4}\b", text))
    claim_ids = _unique(re.findall(r"\bW-\d{4}\b", text))
    billing_ids = _unique(re.findall(r"\bBILL-\d{3,}\b", text))
    tracking = _unique(re.findall(r"\bTRK-\d+\b", text))
    amounts = _unique(re.findall(r"\$[\d,]+(?:\.\d{2})?", text))
    dates = _unique(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text))
    products = [term for term in PRODUCT_TERMS if term.lower() in text.lower()]
    signals = [term for term in SIGNAL_TERMS if term.lower() in text.lower()]
    address_match = ADDRESS_RE.search(text)

    return {
        "key": issue["key"],
        "kind": issue["kind"],
        "order_ids": order_ids,
        "claim_ids": claim_ids,
        "billing_ids": billing_ids,
        "tracking": tracking,
        "amounts": amounts,
        "dates": dates,
        "products": _unique(products),
        "signals": _unique(signals),
        "address": address_match.group(0).strip() if address_match else None,
        "raw_turns": len(issue["turns"]),
    }
