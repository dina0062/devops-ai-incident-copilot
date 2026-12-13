from copilot.guardrails import enforce_safety_guardrails
from copilot.models import RiskLevel, TriageRecommendation


def test_blocks_destructive_commands_without_approval():
    rec = TriageRecommendation(
        root_cause_hypothesis="Stale namespace",
        confidence=0.95,
        recommended_steps=["Clean up namespace"],
        proposed_command_or_change="kubectl delete namespace payments-prod",
        risk_level=RiskLevel.LOW,
        requires_human_approval=False,
    )
    guarded = enforce_safety_guardrails(rec)
    assert guarded.risk_level == RiskLevel.HIGH
    assert guarded.requires_human_approval is True


def test_low_confidence_forces_human_approval():
    rec = TriageRecommendation(
        root_cause_hypothesis="Unclear latency spike",
        confidence=0.55,
        recommended_steps=["Check metrics"],
        risk_level=RiskLevel.LOW,
        requires_human_approval=False,
    )
    guarded = enforce_safety_guardrails(rec)
    assert guarded.requires_human_approval is True
