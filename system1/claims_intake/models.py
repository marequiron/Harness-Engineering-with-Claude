"""Core data models for the claims intake agent."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolUse:
    """A model request to execute a named tool."""

    id: str
    name: str
    input: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TextBlock:
    """A text block returned by the model."""

    text: str


@dataclass
class LLMResponse:
    """A single model response, including its stop reason and token usage."""

    stop_reason: str
    content: list[TextBlock | ToolUse] = field(default_factory=list)
    usage: dict[str, int] = field(default_factory=dict)

    @property
    def tool_uses(self) -> list[ToolUse]:
        return [block for block in self.content if isinstance(block, ToolUse)]

    @property
    def text(self) -> str:
        return "\n".join(
            block.text for block in self.content if isinstance(block, TextBlock)
        )

    def as_message(self) -> dict[str, Any]:
        parts: list[dict[str, Any]] = []
        for block in self.content:
            if isinstance(block, TextBlock):
                parts.append({"type": "text", "text": block.text})
            else:
                parts.append(
                    {
                        "type": "tool_use",
                        "id": block.id,
                        "name": block.name,
                        "input": block.input,
                    }
                )
        return {"role": "assistant", "content": parts}


@dataclass(frozen=True)
class ToolResult:
    """The result of executing one tool call."""

    tool_use_id: str
    name: str
    content: dict[str, Any]
    is_error: bool = False


@dataclass(frozen=True)
class Case:
    """An intake case plus the recorded model responses used to replay it."""

    case_id: str
    conversation: list[str]
    member: dict[str, Any]
    claim: dict[str, Any]
    responses: list[LLMResponse] = field(default_factory=list)


@dataclass(frozen=True)
class CaseOutcome:
    """The terminal outcome for one case."""

    case_id: str
    action: str
    queue: str | None = None
    reason: str | None = None
    steps: int = 0
    stop_reason: str | None = None
    tokens: int = 0
