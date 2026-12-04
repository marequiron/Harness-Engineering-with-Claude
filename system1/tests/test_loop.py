"""Control-flow tests for the stop_reason-driven loop."""

from __future__ import annotations

from claims_intake.agent import run_case

from tests.support import make_case, response, text, tool


def test_tool_use_continues_then_end_turn_routes():
    case = make_case(
        responses=[
            response("tool_use", [tool("classify_claim")], 100, 20),
            response("tool_use", [tool("route_claim", "t2", queue="claims_medical")], 50, 10),
            response("end_turn", [text("Routed.")], 10, 5),
        ]
    )

    outcome, trace = run_case(case)

    assert outcome.action == "route"
    assert outcome.queue == "claims_medical"
    assert outcome.steps == 3
    assert outcome.stop_reason == "end_turn"
    assert [entry["stop_reason"] for entry in trace] == [
        "tool_use",
        "tool_use",
        "end_turn",
    ]


def test_end_turn_without_terminal_action_uses_classification_fallback():
    case = make_case(
        responses=[
            response("tool_use", [tool("classify_claim")], 100, 20),
            response("end_turn", [text("Classification complete.")], 10, 5),
        ]
    )

    outcome, _ = run_case(case)

    assert outcome.action == "route"
    assert outcome.queue == "claims_medical"
    assert outcome.steps == 2


def test_end_turn_without_classification_escalates():
    case = make_case(responses=[response("end_turn", [text("Nothing to do.")], 10, 5)])

    outcome, _ = run_case(case)

    assert outcome.action == "escalate"
    assert outcome.reason == "no_terminal_action"
    assert outcome.stop_reason == "end_turn"


def test_max_tokens_escalates_unexpected_stop_reason():
    case = make_case(responses=[response("max_tokens", [text("cut off")], 10, 5)])

    outcome, trace = run_case(case)

    assert outcome.action == "escalate"
    assert outcome.reason == "unexpected_stop_reason:max_tokens"
    assert outcome.stop_reason == "max_tokens"
    assert len(trace) == 1


def test_provider_exhausted_escalates():
    case = make_case(responses=[])

    outcome, trace = run_case(case)

    assert outcome.action == "escalate"
    assert outcome.reason == "provider_exhausted"
    assert outcome.steps == 0
    assert trace == []


def test_max_steps_exceeded_escalates():
    case = make_case(
        responses=[
            response("tool_use", [tool("classify_claim")], 10, 5),
            response("tool_use", [tool("classify_claim")], 10, 5),
            response("tool_use", [tool("classify_claim")], 10, 5),
        ]
    )

    outcome, trace = run_case(case, max_steps=2)

    assert outcome.action == "escalate"
    assert outcome.reason == "max_steps_exceeded"
    assert outcome.steps == 2
    assert len(trace) == 2


def test_trace_has_one_entry_per_step_with_stop_reasons():
    case = make_case(
        responses=[
            response("tool_use", [tool("classify_claim")], 10, 5),
            response("end_turn", [text("done")], 10, 5),
        ]
    )

    _, trace = run_case(case)

    assert [entry["step"] for entry in trace] == [1, 2]
    assert trace[0]["stop_reason"] == "tool_use"
    assert trace[1]["stop_reason"] == "end_turn"
    assert trace[0]["tool_calls"][0]["name"] == "classify_claim"


def test_token_usage_is_summed_across_steps():
    case = make_case(
        responses=[
            response("tool_use", [tool("classify_claim")], input_tokens=100, output_tokens=20),
            response("tool_use", [tool("route_claim", "t2", queue="claims_medical")], 50, 10),
            response("end_turn", [text("done")], 40, 5),
        ]
    )

    outcome, trace = run_case(case)

    assert outcome.tokens == 225
    assert sum(
        entry["usage"]["input_tokens"] + entry["usage"]["output_tokens"]
        for entry in trace
    ) == 225
