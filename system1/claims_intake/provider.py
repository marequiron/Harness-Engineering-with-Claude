"""Deterministic, recorded model providers."""

from __future__ import annotations

from typing import Any, Iterable

from .models import LLMResponse, TextBlock, ToolUse


class ProviderExhausted(RuntimeError):
    """Raised when a scripted provider has no response left."""


class ScriptedProvider:
    """Returns pre-recorded responses in order."""

    def __init__(self, responses: Iterable[LLMResponse]):
        self._responses = list(responses)
        self.calls = 0

    def complete(self, messages: list[dict[str, Any]]) -> LLMResponse:
        if not self._responses:
            raise ProviderExhausted("scripted provider exhausted")
        self.calls += 1
        return self._responses.pop(0)


def response_from_dict(data: dict[str, Any]) -> LLMResponse:
    """Build an LLMResponse from the JSON fixture shape."""

    content: list[TextBlock | ToolUse] = []
    for part in data.get("content", []):
        if part.get("type") == "text":
            content.append(TextBlock(text=str(part.get("text", ""))))
        elif part.get("type") == "tool_use":
            content.append(
                ToolUse(
                    id=str(part["id"]),
                    name=str(part["name"]),
                    input=dict(part.get("input", {})),
                )
            )
        else:
            raise ValueError(f"unknown content type: {part.get('type')!r}")
    return LLMResponse(
        stop_reason=str(data["stop_reason"]),
        content=content,
        usage=dict(data.get("usage", {})),
    )


def case_from_dict(data: dict[str, Any]) -> "Case":
    """Build a Case from the JSON fixture shape."""

    from .models import Case

    return Case(
        case_id=str(data["case_id"]),
        conversation=list(data.get("conversation", [])),
        member=dict(data.get("member", {})),
        claim=dict(data.get("claim", {})),
        responses=[response_from_dict(item) for item in data.get("responses", [])],
    )
