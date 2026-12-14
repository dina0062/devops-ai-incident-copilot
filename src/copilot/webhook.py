from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel

from copilot.config import get_settings
from copilot.github_pr import PullRequestResult, create_triage_pull_request
from copilot.llm_client import triage_alert_async
from copilot.models import AlertEvent, AlertmanagerPayload, TriageRecommendation
from copilot.prometheus_client import fetch_service_metrics

app = FastAPI(title="DevOps AI Incident Copilot", version="0.1.0")


class TriageResponse(BaseModel):
    alert: AlertEvent
    recommendation: TriageRecommendation
    pull_request: PullRequestResult


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/webhooks/alert", response_model=TriageResponse)
async def receive_alert(event: AlertEvent) -> TriageResponse:
    runbooks_dir = Path(__file__).resolve().parents[2] / "runbooks"
    settings = get_settings()
    if not event.metrics_summary:
        event.metrics_summary = await fetch_service_metrics(event.service, settings=settings)
    recommendation = await triage_alert_async(event, runbooks_dir=runbooks_dir, settings=settings)
    pr_result = await create_triage_pull_request(event, recommendation, settings=settings)
    return TriageResponse(alert=event, recommendation=recommendation, pull_request=pr_result)


@app.post("/webhooks/alertmanager", response_model=list[TriageResponse])
async def receive_alertmanager(payload: AlertmanagerPayload) -> list[TriageResponse]:
    runbooks_dir = Path(__file__).resolve().parents[2] / "runbooks"
    settings = get_settings()
    responses: list[TriageResponse] = []

    for event in payload.to_alert_events():
        event.metrics_summary = await fetch_service_metrics(event.service, settings=settings)
        rec = await triage_alert_async(event, runbooks_dir=runbooks_dir, settings=settings)
        pr_result = await create_triage_pull_request(event, rec, settings=settings)
        responses.append(TriageResponse(alert=event, recommendation=rec, pull_request=pr_result))

    return responses
