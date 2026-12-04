"""Question-answering tests."""

from __future__ import annotations

from retail_context.compress import build_compressed_context
from retail_context.extract import load_conversation, load_questions
from retail_context.qa import answer_question, is_correct

CONVERSATION_PATH = "retail_context/data/conversation.json"
QUESTIONS_PATH = "retail_context/data/eval_questions.json"


def _question(question_id: str):
    questions = load_questions(QUESTIONS_PATH)
    return next(question for question in questions if question["id"] == question_id)


def _context() -> str:
    return build_compressed_context(load_conversation(CONVERSATION_PATH))


def test_q1_refund():
    answer = answer_question(_question("Q1"), _context())

    assert answer == "A-1042; refund $89.99"


def test_q2_tracking():
    answer = answer_question(_question("Q2"), _context())

    assert answer == "TRK-88213; in transit"


def test_q3_missing_part():
    answer = answer_question(_question("Q3"), _context())

    assert answer == "power adapter by 2026-03-22"


def test_q4_warranty():
    answer = answer_question(_question("Q4"), _context())

    assert answer == "W-7719; approved"


def test_q5_billing():
    answer = answer_question(_question("Q5"), _context())

    assert answer == "$54.00; BILL-441"


def test_q6_address():
    answer = answer_question(_question("Q6"), _context())

    assert answer is not None
    assert answer.startswith("742 Cedar Lane")
    assert "2026-03-25" in answer


def test_missing_fact_returns_none():
    assert answer_question(_question("Q2"), "no relevant facts") is None
    assert is_correct(None, ["TRK-88213"]) is False
