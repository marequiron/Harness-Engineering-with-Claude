"""Tool implementations available to the claims intake agent."""

from __future__ import annotations

from typing import Any

from .models import Case, ToolResult, ToolUse


class ToolRegistry:
    """Executes tool calls against one case and records their results."""

    def __init__(self, case: Case):
        self.case = case
        self.calls: list[str] = []

    def execute(self, tool_use: ToolUse) -> ToolResult:
        self.calls.append(tool_use.name)
        handler = getattr(self, f"_{tool_use.name}", None)
        if handler is None:
            return ToolResult(
                tool_use_id=tool_use.id,
                name=tool_use.name,
                content={"error": f"unknown tool: {tool_use.name}"},
                is_error=True,
            )
        try:
            return ToolResult(
                tool_use_id=tool_use.id,
                name=tool_use.name,
                content=handler(**tool_use.input),
            )
        except Exception as exc:  # noqa: BLE001 - tool errors are part of the trace
            return ToolResult(
                tool_use_id=tool_use.id,
                name=tool_use.name,
                content={"error": str(exc)},
                is_error=True,
            )

    # -- read tools -----------------------------------------------------

    def _get_member(self, member_id: str | None = None) -> dict[str, Any]:
        member = dict(self.case.member)
        if member_id and member_id != member.get("member_id"):
            return {"found": False, "member_id": member_id}
        return {"found": True, "member": member}

    def _get_claim(self, claim_id: str | None = None) -> dict[str, Any]:
        claim = dict(self.case.claim)
        if claim_id and claim_id != claim.get("claim_id"):
            return {"found": False, "claim_id": claim_id}
        return {"found": True, "claim": claim}

    def _check_coverage(
        self, member_id: str | None = None, claim_type: str | None = None
    ) -> dict[str, Any]:
        member = self.case.member
        if member_id and member_id != member.get("member_id"):
            return {"found": False, "covered": False}
        coverage = [str(item).lower() for item in member.get("coverage", [])]
        requested = (claim_type or self.case.claim.get("claim_type", "")).lower()
        return {
            "found": True,
            "claim_type": requested,
            "covered": requested in coverage,
            "coverage": coverage,
        }

    # -- classification and terminal actions ----------------------------

    def _classify_claim(self, notes: str | None = None) -> dict[str, Any]:
        claim = self.case.claim
        claim_type = str(claim.get("claim_type", "unknown")).lower()
        complete = bool(claim.get("documentation_complete", False))
        urgent = bool(claim.get("urgent", False))

        confidence = 0.92 if complete else 0.45
        if claim_type == "unknown":
            confidence = 0.2
        if urgent:
            confidence = min(confidence, 0.6)

        return {
            "category": claim_type,
            "confidence": confidence,
            "documentation_complete": complete,
            "urgent": urgent,
            "notes": notes or "",
        }

    def _route_claim(
        self, case_id: str | None = None, queue: str | None = None
    ) -> dict[str, Any]:
        claim_type = str(self.case.claim.get("claim_type", "unknown")).lower()
        destination = queue or f"claims_{claim_type}"
        return {
            "routed": True,
            "case_id": case_id or self.case.case_id,
            "queue": destination,
        }

    def _escalate_case(
        self, case_id: str | None = None, reason: str = "unspecified"
    ) -> dict[str, Any]:
        return {
            "escalated": True,
            "case_id": case_id or self.case.case_id,
            "reason": reason,
        }
