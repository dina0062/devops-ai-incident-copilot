from pathlib import Path
from copilot.guardrails import enforce_safety_guardrails
from copilot.models import AlertEvent, RiskLevel, TriageRecommendation


def load_runbook_snippet(runbooks_dir: Path, alert_name: str) -> tuple[str | None, str]:
    normalized = alert_name.lower().replace("_", "-")
    tokens = [t for t in normalized.replace("kubepod", "crashloop-").split("-") if len(t) > 3]

    for md_file in sorted(runbooks_dir.glob("*.md")):
        stem = md_file.stem.lower()
        if stem in normalized or normalized in stem or any(tok in stem for tok in tokens):
            content = md_file.read_text(encoding="utf-8")[:1200]
            return md_file.name, content

    return None, "No matching runbook found. Gather logs, recent changes, and metrics first."


def build_triage_prompt(alert: AlertEvent, runbook_name: str | None, runbook_text: str) -> str:
    return (
        "You are a senior DevOps incident triage assistant.\n"
        "Return concise, verifiable diagnostics without fabricating metrics or logs.\n\n"
        f"Alert: {alert.alert_name} (severity={alert.severity}, env={alert.environment})\n"
        f"Service: {alert.service}\n"
        f"Recent Deploy SHA: {alert.recent_deploy_sha or 'unknown'}\n"
        f"Summary: {alert.summary}\n"
        f"Live Prometheus Metrics:\n{alert.metrics_summary or '(none provided)'}\n\n"
        f"Log Excerpt:\n{alert.log_excerpt or '(none provided)'}\n\n"
        f"Runbook ({runbook_name or 'none'}):\n{runbook_text}\n"
    )


def heuristic_triage(alert: AlertEvent, runbooks_dir: Path = Path("runbooks")) -> TriageRecommendation:
    """Deterministic fallback/baseline triage used in tests or when no LLM key is set."""
    rb_name, _ = load_runbook_snippet(runbooks_dir, alert.alert_name)
    lower_logs = alert.log_excerpt.lower()

    if "oomkilled" in lower_logs or "exit code 137" in lower_logs or "crashloop" in alert.alert_name.lower():
        rec = TriageRecommendation(
            root_cause_hypothesis="Container exceeded memory limit (OOMKilled) or failed startup health check.",
            confidence=0.82,
            recommended_steps=[
                f"Inspect previous pod/container logs and memory usage for {alert.service} in {alert.environment}.",
                f"Compare against recent commit {alert.recent_deploy_sha or 'HEAD~1'} for memory leaks or payload spikes.",
                "Validate memory request/limit sizing in staging before applying changes.",
            ],
            proposed_command_or_change=f"kubectl describe pod -l app={alert.service}",
            risk_level=RiskLevel.LOW,
            requires_human_approval=False,
            matched_runbook=rb_name,
        )
    else:
        rec = TriageRecommendation(
            root_cause_hypothesis="Elevated error rate or latency; correlate recent deployment with upstream dependency errors.",
            confidence=0.65,
            recommended_steps=[
                f"Check error rate breakdown by status code and endpoint for {alert.service}.",
                f"Review recent deployment {alert.recent_deploy_sha or 'latest'} and config drift.",
            ],
            proposed_command_or_change=None,
            risk_level=RiskLevel.MEDIUM,
            requires_human_approval=True,
            matched_runbook=rb_name,
        )

    return enforce_safety_guardrails(rec)
