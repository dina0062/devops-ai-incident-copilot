# DevOps AI Incident Copilot (`devops-ai-incident-copilot`)
DevOps AI project that ingests webhook alerts

![CI Status](https://img.shields.io/badge/CI-passing-brightgreen)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

An event-driven **DevOps AI** triage service that ingests observability alerts (Prometheus Alertmanager, AWS CloudWatch, or Grafana), enriches them with recent deployment metadata and Markdown runbooks, generates structured root-cause hypotheses, and enforces deterministic safety guardrails before any infrastructure mutation is proposed.

---

## Why This Project Exists

Modern on-call teams lose critical minutes during incidents manually cross-referencing alert payloads, deployment SHAs, and scattered runbooks. Pure LLM agents, however, introduce unacceptable operational risks—such as hallucinated commands or unapproved destructive actions in production.

**DevOps AI Incident Copilot** bridges this gap by combining:
1. **Bounded Context Assembly:** Attaches only the matched Markdown runbook and truncated log excerpts to prevent prompt bloat and context drift.
2. **Deterministic Fallback & Guardrails:** Enforces regex and confidence-based policy checks (`enforce_safety_guardrails`) so destructive commands (`terraform destroy`, `kubectl delete`, `--force`) or low-confidence diagnoses (`< 0.75`) always require human approval.
3. **Production-Ready Engineering:** Built with typed Pydantic schemas, FastAPI health probes, unit-tested safety policies, and automated GitHub Actions CI.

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
# DevOps AI Incident Copilot

An incident triage and remediation assistant built with **Python 3.11**, **FastAPI**, and **Pydantic** for DevOps and SRE workflows. It ingests alert webhooks (both generic payloads and **Prometheus Alertmanager** payloads), correlates incident context with runbooks and live Prometheus metrics, applies deterministic safety guardrails, and optionally opens GitHub Pull Requests for remediation proposals—with automatic fallback to heuristic triage when LLM inference is unavailable or disabled.

---

## Key Features

- **Webhook Ingestion (`/webhooks/alert` & `/webhooks/alertmanager`)**: Normalizes direct alert events and multi-alert Alertmanager payloads into a unified `AlertEvent` model.
- **Runbook & Prometheus Enrichment**: Matches alerts against Markdown runbooks in `runbooks/` and optionally queries the Prometheus HTTP API for service metrics context.
- **Deterministic Safety Guardrails**: Evaluates proposed commands and risk levels (`low`, `medium`, `high`), blocking destructive or high-risk actions and setting `requires_human_approval` when confidence is low or changes are ambiguous.
- **Resilient LLM + Heuristic Fallback**: Supports LLM-backed triage with graceful fallback to rule-based `heuristic_triage` on timeouts, HTTP/schema errors, missing API keys, or heuristic mode.
- **Automated GitHub Pull Request Proposals**: Optionally creates remediation branches and Pull Requests via the GitHub API when explicitly enabled (`GITHUB_PR_ENABLED=true`).
- **Observability & CI/CD**: Exposes `/healthz` and Prometheus `/metrics` (`copilot_alerts_processed_total`, `copilot_guardrail_blocks_total`, `copilot_llm_fallbacks_total`), ships with a multi-stage non-root `Dockerfile`, and runs linting, unit tests, container smoke tests, and GHCR pushes via GitHub Actions.

---

## Project Structure

```text
devops-ai-incident-copilot/
├── .github/
│   └── workflows/
│       └── ci.yml
├── docs/
│   ├── alert-oomkilled-response.png
│   └── alertmanager-5xx-response.png
├── monitoring/
│   └── prometheus.yml
├── runbooks/
├── src/
│   └── copilot/
│       ├── config.py
│       ├── github_pr.py
│       ├── llm_client.py
│       ├── metrics.py
│       ├── models.py
│       ├── prometheus_client.py
│       ├── triage.py
│       └── webhook.py
├── tests/
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md

1. Run Locally with Uvicorn
python -m venv .venv
source .venv/bin/activate  # On Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn copilot.webhook:app --reload --port 8000

Open Swagger UI at http://localhost:8000/docs or verify health at http://localhost:8000/healthz.

2. Run with Docker / Docker Compose
docker compose up --build -d

Testing & Live Demo
Direct Alert Webhook (/webhooks/alert)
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

Prometheus Alertmanager Webhook (/webhooks/alertmanager)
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

Running Tests & Linter
ruff check src tests
pytest -v
