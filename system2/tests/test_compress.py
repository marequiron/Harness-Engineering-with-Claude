"""Compression quality tests."""

from __future__ import annotations

from retail_context.compress import build_compressed_context
from retail_context.extract import load_conversation
from retail_context.tokens import count_tokens

CONVERSATION_PATH = "retail_context/data/conversation.json"


def _context() -> str:
    return build_compressed_context(load_conversation(CONVERSATION_PATH))


def test_compression_contains_all_issue_anchors():
    context = _context()

    for anchor in ("A-1042", "B-2087", "C-3311", "W-7719", "BILL-441", "742 Cedar Lane"):
        assert anchor in context


def test_compression_preserves_amounts():
    context = _context()

    assert "$89.99" in context
    assert "$54.00" in context


def test_compression_preserves_dates():
    context = _context()

    assert "2026-03-22" in context
    assert "2026-03-25" in context


def test_compression_preserves_tracking():
    assert "TRK-88213" in _context()


def test_compression_reduces_tokens_below_half():
    conversation = load_conversation(CONVERSATION_PATH)
    raw = "\n".join(f"{turn['role']}: {turn['text']}" for turn in conversation)

    assert count_tokens(_context()) < count_tokens(raw) * 0.5


def test_compression_is_deterministic():
    conversation = load_conversation(CONVERSATION_PATH)

    assert build_compressed_context(conversation) == build_compressed_context(conversation)


def test_critical_facts_first_and_open_questions_last():
    context = _context()

    assert context.startswith("# Compressed support context")
    assert context.index("## Critical facts") < context.index("## Issue threads")
    assert context.index("## Issue threads") < context.index("## Open questions")
    assert context.rstrip().endswith("Which replacement parts are outstanding?")
