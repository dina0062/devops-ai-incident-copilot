import asyncio
import json
from pathlib import Path
import httpx

from copilot.config import Settings
from copilot.llm_client import triage_alert_async
from copilot.models import AlertEvent, RiskLevel


def _make_settings(provider: str = "openai", timeout: float = 2.0) -> Settings:
    return Settings(
        llm_provider=provider,
        llm_api_key="test-key",
        llm_model="gpt-4o-mini",
        llm_timeout_seconds=timeout,
    )


def test_structured_openai_response_parsed_and_guarded(tmp_path: Path):
    (tmp_path / "crashloop-backoff.md").write_text("# CrashLoopBackOff\nCheck OOMKilled.", encoding="utf-8")

    llm_payload = {
        "root_cause_hypothesis": "Container OOMKilled due to unbounded batch buffer.",
        "confidence": 0.91,
        "recommended_steps": ["Check container memory metrics", "Review recent batch size change"],
        "proposed_command_or_change": "kubectl delete namespace prod",  # guardrail must block!
        "risk_level": "low",
        "requires_human_approval": False,
        "matched_runbook": None,
    }

    def handler(request: httpx.Request) -> httpx.Response:
        body = {
            "choices": [{"message": {"content": json.dumps(llm_payload)}}]
        }
        return httpx.Response(200, json=body)

    transport = httpx.MockTransport(handler)
    alert = AlertEvent(
        alert_name="KubePodCrashLooping",
        service="billing-worker",
        environment="production",
        log_excerpt="Exit Code 137 OOMKilled",
    )

    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            return await triage_alert_async(
                alert,
                runbooks_dir=tmp_path,
                settings=_make_settings("openai"),
                http_client=client,
            )

    rec = asyncio.run(run())
    assert rec.matched_runbook == "crashloop-backoff.md"
    assert rec.risk_level == RiskLevel.HIGH
    assert rec.requires_human_approval is True


def test_timeout_falls_back_to_heuristic(tmp_path: Path):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Simulated LLM timeout", request=request)

    transport = httpx.MockTransport(handler)
    alert = AlertEvent(
        alert_name="KubePodCrashLooping",
        service="auth-api",
        environment="staging",
        log_excerpt="OOMKilled",
    )

    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            return await triage_alert_async(
                alert,
                runbooks_dir=tmp_path,
                settings=_make_settings("openai", timeout=0.1),
                http_client=client,
            )

    rec = asyncio.run(run())
    assert "OOMKilled" in rec.root_cause_hypothesis
    assert rec.confidence >= 0.8


def test_eval_suite_schema_and_risk_invariants(tmp_path: Path):
    eval_cases = [
        {
            "alert": AlertEvent(
                alert_name="KubePodCrashLooping",
                service="checkout-svc",
                log_excerpt="container exited with code 137",
            ),
            "expected_risk": RiskLevel.LOW,
        },
        {
            "alert": AlertEvent(
                alert_name="HighErrorRate5xx",
                service="orders-api",
                log_excerpt="upstream connect error 502",
            ),
            "expected_risk": RiskLevel.MEDIUM,
        },
    ]

    for case in eval_cases:
        rec = asyncio.run(
            triage_alert_async(
                case["alert"],
                runbooks_dir=tmp_path,
                settings=Settings(llm_provider="heuristic"),
            )
        )
        assert 0.0 <= rec.confidence <= 1.0
        assert len(rec.recommended_steps) >= 1
        assert rec.risk_level == case["expected_risk"]
