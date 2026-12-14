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
    metrics_summary: str = Field(default="")


class AlertmanagerAlert(BaseModel):
    status: str = "firing"
    labels: dict[str, str] = Field(default_factory=dict)
    annotations: dict[str, str] = Field(default_factory=dict)


class AlertmanagerPayload(BaseModel):
    status: str = "firing"
    alerts: list[AlertmanagerAlert] = Field(default_factory=list)

    def to_alert_events(self) -> list[AlertEvent]:
        events: list[AlertEvent] = []
        for item in self.alerts:
            if item.status != "firing":
                continue
            labels = item.labels
            annotations = item.annotations
            events.append(
                AlertEvent(
                    alert_name=labels.get("alertname", "UnknownAlert"),
                    service=labels.get("service") or labels.get("app") or labels.get("pod") or "unknown-service",
                    environment=labels.get("env") or labels.get("environment") or "production",
                    severity=labels.get("severity", "warning"),
                    summary=annotations.get("summary") or annotations.get("description") or "",
                    recent_deploy_sha=labels.get("commit_sha") or labels.get("version"),
                    log_excerpt=annotations.get("log_excerpt", ""),
                )
            )
        return events


class TriageRecommendation(BaseModel):
    root_cause_hypothesis: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    recommended_steps: list[str]
    proposed_command_or_change: str | None = None
    risk_level: RiskLevel = RiskLevel.MEDIUM
    requires_human_approval: bool = True
    matched_runbook: str | None = None
