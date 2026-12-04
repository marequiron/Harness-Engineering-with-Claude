"""The agentic loop driven by the model's stop_reason.

The loop continues while the model asks for tools (``stop_reason ==
"tool_use"``), finishes on ``"end_turn"``, and escalates on anything else or
when the step budget is exhausted.
"""

from __future__ import annotations

from typing import Any

from .models import Case, CaseOutcome, LLMResponse, TextBlock, ToolResult
from .provider import ProviderExhausted, ScriptedProvider
from .tools import ToolRegistry

CONFIDENCE_THRESHOLD = 0.8
MAX_STEPS_DEFAULT = 8


def run_case(
    case: Case, max_steps: int = MAX_STEPS_DEFAULT
) -> tuple[CaseOutcome, list[dict[str, Any]]]:
    """Run one case to a terminal outcome.

    Returns the outcome and a JSON-serializable trace with one entry per step.
    """

    provider = ScriptedProvider(case.responses)
    registry = ToolRegistry(case)
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": "You are a claims intake agent. Classify, then route or escalate.",
        },
        {"role": "user", "content": "\n".join(case.conversation)},
    ]
    trace: list[dict[str, Any]] = []
    tool_results: list[ToolResult] = []
    total_tokens = 0

    for step in range(1, max_steps + 1):
        try:
            response = provider.complete(messages)
        except ProviderExhausted:
            return (
                _escalate_outcome(
                    case, "provider_exhausted", step - 1, None, total_tokens
                ),
                trace,
            )

        total_tokens += int(response.usage.get("input_tokens", 0)) + int(
            response.usage.get("output_tokens", 0)
        )
        step_trace: dict[str, Any] = {
            "step": step,
            "stop_reason": response.stop_reason,
            "usage": response.usage,
            "tool_calls": [
                {"id": tool.id, "name": tool.name, "input": tool.input}
                for tool in response.tool_uses
            ],
            "tool_results": [],
            "text": response.text,
        }

        if response.stop_reason == "tool_use":
            messages.append(response.as_message())
            new_results: list[ToolResult] = []
            for tool_use in response.tool_uses:
                result = registry.execute(tool_use)
                new_results.append(result)
                step_trace["tool_results"].append(
                    {
                        "tool_use_id": result.tool_use_id,
                        "name": result.name,
                        "is_error": result.is_error,
                        "content": result.content,
                    }
                )
            tool_results.extend(new_results)
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": result.tool_use_id,
                            "content": result.content,
                            "is_error": result.is_error,
                        }
                        for result in new_results
                    ],
                }
            )
            trace.append(step_trace)
            continue

        if response.stop_reason == "end_turn":
            trace.append(step_trace)
            return _finalize(case, response, tool_results, step, total_tokens), trace

        trace.append(step_trace)
        return (
            _escalate_outcome(
                case,
                f"unexpected_stop_reason:{response.stop_reason}",
                step,
                response.stop_reason,
                total_tokens,
            ),
            trace,
        )

    return (
        _escalate_outcome(
            case, "max_steps_exceeded", max_steps, None, total_tokens
        ),
        trace,
    )


def _finalize(
    case: Case,
    response: LLMResponse,
    tool_results: list[ToolResult],
    step: int,
    tokens: int,
) -> CaseOutcome:
    terminal = [
        result
        for result in tool_results
        if result.name in {"route_claim", "escalate_case"} and not result.is_error
    ]
    if terminal:
        last = terminal[-1]
        if last.name == "escalate_case":
            return CaseOutcome(
                case_id=case.case_id,
                action="escalate",
                reason=str(last.content.get("reason", "unspecified")),
                steps=step,
                stop_reason=response.stop_reason,
                tokens=tokens,
            )
        return CaseOutcome(
            case_id=case.case_id,
            action="route",
            queue=str(last.content.get("queue", "claims_unknown")),
            steps=step,
            stop_reason=response.stop_reason,
            tokens=tokens,
        )

    classifications = [
        result
        for result in tool_results
        if result.name == "classify_claim" and not result.is_error
    ]
    if classifications:
        classification = classifications[-1].content
        confidence = float(classification.get("confidence", 0.0))
        complete = bool(classification.get("documentation_complete", False))
        if confidence >= CONFIDENCE_THRESHOLD and complete:
            category = str(classification.get("category", "unknown"))
            return CaseOutcome(
                case_id=case.case_id,
                action="route",
                queue=f"claims_{category}",
                steps=step,
                stop_reason=response.stop_reason,
                tokens=tokens,
            )

    return _escalate_outcome(
        case, "no_terminal_action", step, response.stop_reason, tokens
    )


def _escalate_outcome(
    case: Case,
    reason: str,
    steps: int,
    stop_reason: str | None,
    tokens: int,
) -> CaseOutcome:
    return CaseOutcome(
        case_id=case.case_id,
        action="escalate",
        reason=reason,
        steps=steps,
        stop_reason=stop_reason,
        tokens=tokens,
    )
