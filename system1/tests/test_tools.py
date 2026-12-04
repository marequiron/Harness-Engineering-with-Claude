"""Tool registry tests."""

from __future__ import annotations

from claims_intake.models import ToolUse
from claims_intake.tools import ToolRegistry

from tests.support import make_case


def _registry(**overrides):
    return ToolRegistry(make_case(**overrides))


def test_get_member_found_and_not_found():
    registry = _registry()

    found = registry.execute(ToolUse("t1", "get_member", {}))
    missing = registry.execute(ToolUse("t2", "get_member", {"member_id": "M-other"}))

    assert found.is_error is False
    assert found.content["found"] is True
    assert found.content["member"]["member_id"] == "M-C-1"
    assert missing.content == {"found": False, "member_id": "M-other"}


def test_get_claim_found_and_not_found():
    registry = _registry()

    found = registry.execute(ToolUse("t1", "get_claim", {"claim_id": "C-1"}))
    missing = registry.execute(ToolUse("t2", "get_claim", {"claim_id": "C-999"}))

    assert found.content["found"] is True
    assert found.content["claim"]["claim_type"] == "medical"
    assert missing.content == {"found": False, "claim_id": "C-999"}


def test_check_coverage_covered_and_not_covered():
    registry = _registry(coverage=("medical",), claim_type="vision")

    not_covered = registry.execute(
        ToolUse("t1", "check_coverage", {"claim_type": "vision"})
    )
    covered = registry.execute(ToolUse("t2", "check_coverage", {"claim_type": "medical"}))

    assert not_covered.content["covered"] is False
    assert covered.content["covered"] is True
    assert covered.content["coverage"] == ["medical"]


def test_classify_claim_complete_is_high_confidence():
    registry = _registry(complete=True, claim_type="medical")

    result = registry.execute(ToolUse("t1", "classify_claim", {}))

    assert result.content["category"] == "medical"
    assert result.content["confidence"] == 0.92
    assert result.content["documentation_complete"] is True


def test_classify_claim_incomplete_is_low_confidence():
    registry = _registry(complete=False)

    result = registry.execute(ToolUse("t1", "classify_claim", {}))

    assert result.content["confidence"] == 0.45
    assert result.content["documentation_complete"] is False


def test_classify_urgent_caps_confidence():
    registry = _registry(complete=True, urgent=True)

    result = registry.execute(ToolUse("t1", "classify_claim", {}))

    assert result.content["confidence"] == 0.6
    assert result.content["urgent"] is True


def test_route_claim_and_escalate_case():
    registry = _registry()

    routed = registry.execute(ToolUse("t1", "route_claim", {"queue": "claims_vision"}))
    escalated = registry.execute(
        ToolUse("t2", "escalate_case", {"reason": "missing_documentation"})
    )

    assert routed.content == {
        "routed": True,
        "case_id": "C-1",
        "queue": "claims_vision",
    }
    assert escalated.content == {
        "escalated": True,
        "case_id": "C-1",
        "reason": "missing_documentation",
    }


def test_unknown_tool_and_tool_exception_are_error_results():
    registry = _registry()

    unknown = registry.execute(ToolUse("t1", "not_a_tool", {}))
    bad_input = registry.execute(ToolUse("t2", "route_claim", {"unexpected": "value"}))

    assert unknown.is_error is True
    assert "unknown tool" in unknown.content["error"]
    assert bad_input.is_error is True
    assert "unexpected" in bad_input.content["error"]
