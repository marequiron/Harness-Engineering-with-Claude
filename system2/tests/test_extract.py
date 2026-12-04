"""Issue segmentation and fact extraction tests."""

from __future__ import annotations

from retail_context.extract import (
    extract_facts,
    load_conversation,
    segment_issues,
)

CONVERSATION_PATH = "retail_context/data/conversation.json"


def _facts_by_key():
    conversation = load_conversation(CONVERSATION_PATH)
    return {
        issue["key"]: extract_facts(issue) for issue in segment_issues(conversation)
    }


def test_load_conversation_returns_turns():
    conversation = load_conversation(CONVERSATION_PATH)

    assert len(conversation) == 38
    assert conversation[0]["role"] == "agent"
    assert "A-1042" in conversation[1]["text"]


def test_segment_issues_finds_all_threads():
    issues = segment_issues(load_conversation(CONVERSATION_PATH))

    assert len(issues) == 8


def test_segment_issue_keys_are_in_order():
    issues = segment_issues(load_conversation(CONVERSATION_PATH))

    assert [issue["key"] for issue in issues] == [
        "general",
        "shoes",
        "coffee",
        "lamp",
        "warranty",
        "billing",
        "address",
        "summary",
    ]


def test_extract_facts_finds_order_ids():
    facts = _facts_by_key()

    assert facts["shoes"]["order_ids"] == ["A-1042"]
    assert facts["coffee"]["order_ids"] == ["B-2087"]
    assert facts["lamp"]["order_ids"] == ["C-3311"]


def test_extract_facts_finds_amounts_and_dates():
    facts = _facts_by_key()

    assert "$89.99" in facts["shoes"]["amounts"]
    assert "$54.00" in facts["billing"]["amounts"]
    assert "2026-03-02" in facts["shoes"]["dates"]
    assert "2026-03-22" in facts["lamp"]["dates"]


def test_extract_facts_finds_tracking_claim_billing_and_address():
    facts = _facts_by_key()

    assert facts["coffee"]["tracking"] == ["TRK-88213"]
    assert facts["warranty"]["claim_ids"] == ["W-7719"]
    assert facts["billing"]["billing_ids"] == ["BILL-441"]
    assert "742 Cedar Lane" in facts["address"]["address"]
