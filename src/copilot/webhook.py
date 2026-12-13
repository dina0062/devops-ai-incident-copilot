from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel
from copilot.models import AlertEvent, TriageRecommendation
from copilot.triage import heuristic_triage

app = FastAPI(title="DevOps AI Incident Copilot", version="0.1.0")


class TriageResponse(BaseModel):
    alert: AlertEvent
    recommendation: TriageRecommendation


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/webhooks/alert", response_model=TriageResponse)
def receive_alert(event: AlertEvent) -> TriageResponse:
    runbooks_dir = Path(__file__).resolve().parents[2] / "runbooks"
    recommendation = heuristic_triage(event, runbooks_dir=runbooks_dir)
    return TriageResponse(alert=event, recommendation=recommendation)
