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
