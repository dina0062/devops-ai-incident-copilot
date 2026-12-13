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
