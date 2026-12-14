# DevOps AI Incident Copilot (`devops-ai-incident-copilot`)

DevOps AI project that ingests webhook alerts, enriches incident context with runbooks and metrics, enforces deterministic safety guardrails, and proposes remediation steps or GitHub Pull Requests.

![CI Status](https://img.shields.io/badge/CI-passing-brightgreen)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

An event-driven **DevOps AI** triage service that ingests observability alerts (Prometheus Alertmanager, AWS CloudWatch, or Grafana), enriches them with recent deployment metadata and Markdown runbooks, generates structured root-cause hypotheses, and enforces deterministic safety guardrails before any infrastructure mutation is proposed.

---

## System Architecture

```mermaid
flowchart LR
    A[Alertmanager / CloudWatch / Grafana] -->|POST /webhooks/alert| B[FastAPI Webhook Receiver]
    B --> C[Runbook & Context Loader]
    C -->|Matched Runbook + Logs| D[Triage Engine\nLLM / Heuristic Fallback]
    D --> E{Deterministic Safety Guardrails}
    E -->|Destructive Pattern or Confidence < 0.75| F[Force requires_human_approval = true\nEscalate to On-Call Engineer]
    E -->|Low Risk & High Confidence| G[Structured Diagnostic Summary\n& Safe Inspection Command]

---

python -m venv .venv
source .venv/bin/activate  # On Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn copilot.webhook:app --reload --port 8000

Open Swagger UI at http://localhost:8000/docs or verify health at http://localhost:8000/healthz.

docker compose up --build -d

##Testing
curl -X POST http://localhost:8000/webhooks/alert \
  -H "Content-Type: application/json" \
  -d '{
    "alert_name": "KubePodCrashLooping",
    "service": "payment-worker",
    "environment": "production",
    "severity": "critical",
    "summary": "Pod payment-worker restarted 6 times in 10 minutes",
    "recent_deploy_sha": "a1b2c3d",
    "log_excerpt": "FATAL: container terminated with Exit Code 137 (OOMKilled)"
  }'

curl -X POST http://localhost:8000/webhooks/alertmanager \
  -H "Content-Type: application/json" \
  -d '{
    "status": "firing",
    "alerts": [
      {
        "status": "firing",
        "labels": {
          "alertname": "HighErrorRate5xx",
          "service": "checkout-api",
          "env": "production",
          "severity": "warning",
          "commit_sha": "9f8e7d6"
        },
        "annotations": {
          "summary": "HTTP 5xx error rate exceeded 5% over 5m",
          "description": "Upstream connection refused on payment gateway",
          "log_excerpt": "502 Bad Gateway: dial tcp 10.20.4.12:8080: connect: connection refused"
        }
      }
    ]
  }'
