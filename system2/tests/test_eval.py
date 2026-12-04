"""Evaluation tests for full versus truncation control."""

from __future__ import annotations

from retail_context.compress import build_compressed_context, control_context
from retail_context.extract import load_conversation, load_questions
from retail_context.qa import evaluate
from retail_context.tokens import count_tokens

CONVERSATION_PATH = "retail_context/data/conversation.json"
QUESTIONS_PATH = "retail_context/data/eval_questions.json"


def _records():
    conversation = load_conversation(CONVERSATION_PATH)
    questions = load_questions(QUESTIONS_PATH)
    full = build_compressed_context(conversation)
    baseline = control_context(conversation, count_tokens(full))
    return evaluate(questions, full, baseline)


def test_full_context_scores_six():
    records = _records()

    assert sum(1 for record in records if record["full_correct"]) == 6


def test_control_scores_less_than_full():
    records = _records()
    full = sum(1 for record in records if record["full_correct"])
    control = sum(1 for record in records if record["control_correct"])

    assert control < full


def test_eval_records_have_expected_schema():
    records = _records()

    assert len(records) == 6
    for record in records:
        assert {
            "id",
            "kind",
            "question",
            "expected_contains",
            "full_answer",
            "full_correct",
            "control_answer",
            "control_correct",
        } <= set(record)
