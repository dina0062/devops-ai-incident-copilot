import re
from copilot.models import RiskLevel, TriageRecommendation

DESTRUCTIVE_PATTERNS = [
    r"\bterraform\s+destroy\b",
    r"\bkubectl\s+delete\s+(namespace|ns|deployment|statefulset|pvc)\b",
    r"\brm\s+-rf\b",
    r"\bdrop\s+(table|database)\b",
    r"\bforce-push\b|--force\b",
]


def enforce_safety_guardrails(rec: TriageRecommendation) -> TriageRecommendation:
    """Ensure high-risk or destructive suggestions always require explicit human approval."""
    payload_text = " ".join(
        [
            rec.root_cause_hypothesis,
            rec.proposed_command_or_change or "",
            " ".join(rec.recommended_steps),
        ]
    )

    is_destructive = any(
        re.search(pattern, payload_text, flags=re.IGNORECASE)
        for pattern in DESTRUCTIVE_PATTERNS
    )

    if is_destructive:
        rec.risk_level = RiskLevel.HIGH
        rec.requires_human_approval = True

    if rec.environment_prod_override() if hasattr(rec, "environment_prod_override") else False:
        rec.requires_human_approval = True

    if rec.risk_level in (RiskLevel.MEDIUM, RiskLevel.HIGH) or rec.confidence < 0.75:
        rec.requires_human_approval = True

    return rec
