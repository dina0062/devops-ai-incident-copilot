from enum import Enum
from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AlertEvent(BaseModel):
    alert_name: str = Field(..., min_length=1)
    service: str = Field(..., min_length=1)
    environment: str = Field(default="staging")
    severity: str = Field(default="warning")
    summary: str = Field(default="")
    recent_deploy_sha: str | None = None
    log_excerpt: str = Field(default="")


class TriageRecommendation(BaseModel):
    root_cause_hypothesis: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    recommended_steps: list[str]
    proposed_command_or_change: str | None = None
    risk_level: RiskLevel = RiskLevel.MEDIUM
    requires_human_approval: bool = True
    matched_runbook: str | None = None
