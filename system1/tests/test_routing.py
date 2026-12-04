"""Routing and escalation rule tests."""

from __future__ import annotations

from claims_intake.agent import run_case

from tests.support import make_case, response, text, tool


def test_route_when_confidence_and_docs_pass():
    case = make_case(
        complete=True,
        responses=[
            response("tool_use", [tool("classify_claim")]),
            response("end_turn", [text("done")]),
        ],
    )

    outcome, _ = run_case(case)

    assert outcome.action == "route"
    assert outcome.queue == "claims_medical"


def test_escalate_missing_documentation():
    case = make_case(
        complete=False,
        responses=[
            response("tool_use", [tool("classify_claim")]),
            response(
                "tool_use",
                [tool("escalate_case", "t2", reason="missing_documentation")],
            ),
            response("end_turn", [text("escalated")]),
        ],
    )

    outcome, _ = run_case(case)

    assert outcome.action == "escalate"
    assert outcome.reason == "missing_documentation"


def test_escalate_urgent_review():
    case = make_case(
        urgent=True,
        responses=[
            response("tool_use", [tool("classify_claim")]),
            response("tool_use", [tool("escalate_case", "t2", reason="urgent_review")]),
            response("end_turn", [text("escalated")]),
        ],
    )

    outcome, _ = run_case(case)

    assert outcome.action == "escalate"
    assert outcome.reason == "urgent_review"


def test_escalate_unknown_claim_type():
    case = make_case(
        claim_type="unknown",
        responses=[
            response("tool_use", [tool("classify_claim")]),
            response(
                "tool_use",
                [tool("escalate_case", "t2", reason="unknown_claim_type")],
            ),
            response("end_turn", [text("escalated")]),
        ],
    )

    outcome, _ = run_case(case)

    assert outcome.action == "escalate"
    assert outcome.reason == "unknown_claim_type"


def test_explicit_route_tool_wins_over_classification():
    case = make_case(
        responses=[
            response("tool_use", [tool("classify_claim")]),
            response("tool_use", [tool("route_claim", "t2", queue="claims_vision")]),
            response("end_turn", [text("done")]),
        ],
    )

    outcome, _ = run_case(case)

    assert outcome.action == "route"
    assert outcome.queue == "claims_vision"


def test_explicit_escalate_tool_wins_over_route():
    case = make_case(
        responses=[
            response("tool_use", [tool("route_claim")]),
            response(
                "tool_use",
                [tool("escalate_case", "t2", reason="manual_review")],
            ),
            response("end_turn", [text("escalated")]),
        ],
    )

    outcome, _ = run_case(case)

    assert outcome.action == "escalate"
    assert outcome.reason == "manual_review"
