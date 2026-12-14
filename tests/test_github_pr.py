import asyncio
import httpx

from copilot.config import Settings
from copilot.github_pr import create_triage_pull_request
from copilot.models import AlertEvent, RiskLevel, TriageRecommendation


def test_skips_when_disabled():
    alert = AlertEvent(alert_name="KubePodCrashLooping", service="payment-worker")
    rec = TriageRecommendation(
        root_cause_hypothesis="OOMKilled",
        confidence=0.85,
        recommended_steps=["Inspect pod logs"],
        risk_level=RiskLevel.LOW,
        requires_human_approval=False,
    )
    settings = Settings(github_pr_enabled=False)

    result = asyncio.run(create_triage_pull_request(alert, rec, settings=settings))
    assert result.created is False
    assert result.pr_url is None


def test_creates_branch_file_and_draft_pr():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.method == "GET" and request.url.path.endswith("/git/ref/heads/main"):
            return httpx.Response(200, json={"object": {"sha": "abc123def456"}})
        if request.method == "POST" and request.url.path.endswith("/git/refs"):
            return httpx.Response(201, json={"ref": "refs/heads/copilot/test"})
        if request.method == "PUT" and "/contents/" in request.url.path:
            return httpx.Response(201, json={"content": {"path": "runbooks/proposals/test.md"}})
        if request.method == "POST" and request.url.path.endswith("/pulls"):
            return httpx.Response(
                201,
                json={"number": 42, "html_url": "https://github.com/dina0062/devops-ai-incident-copilot/pull/42"},
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    alert = AlertEvent(
        alert_name="KubePodCrashLooping",
        service="payment-worker",
        environment="production",
        log_excerpt="Exit Code 137 OOMKilled",
    )
    rec = TriageRecommendation(
        root_cause_hypothesis="Container exceeded memory limit.",
        confidence=0.88,
        recommended_steps=["Increase memory limit in staging first"],
        proposed_command_or_change="kubectl describe pod -l app=payment-worker",
        risk_level=RiskLevel.LOW,
        requires_human_approval=False,
        matched_runbook="crashloop-backoff.md",
    )
    settings = Settings(
        github_pr_enabled=True,
        github_token="ghp_test_token",
        github_repository="dina0062/devops-ai-incident-copilot",
        github_base_branch="main",
    )

    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            return await create_triage_pull_request(alert, rec, settings=settings, http_client=client)

    res = asyncio.run(run())
    assert res.created is True
    assert res.pr_number == 42
    assert res.pr_url == "https://github.com/dina0062/devops-ai-incident-copilot/pull/42"
    assert [m for m, _ in calls] == ["GET", "POST", "PUT", "POST"]
