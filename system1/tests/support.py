"""Shared builders for the claims-intake test suite."""

from __future__ import annotations

from claims_intake.models import Case, LLMResponse, TextBlock, ToolUse


def tool(name: str, call_id: str = "t1", **inputs):
    return ToolUse(id=call_id, name=name, input=inputs)


def text(value: str):
    return TextBlock(text=value)


def response(stop_reason: str, content=(), input_tokens: int = 10, output_tokens: int = 5):
    return LLMResponse(
        stop_reason=stop_reason,
        content=list(content),
        usage={"input_tokens": input_tokens, "output_tokens": output_tokens},
    )


def make_case(
    case_id: str = "C-1",
    claim_type: str = "medical",
    complete: bool = True,
    urgent: bool = False,
    coverage=("medical",),
    responses=(),
) -> Case:
    return Case(
        case_id=case_id,
        conversation=["Member describes the claim."],
        member={
            "member_id": f"M-{case_id}",
            "name": "Test Member",
            "coverage": list(coverage),
        },
        claim={
            "claim_id": case_id,
            "claim_type": claim_type,
            "amount": 100.0,
            "documentation_complete": complete,
            "urgent": urgent,
        },
        responses=list(responses),
    )
