import asyncio
import httpx
from fastapi.testclient import TestClient

from copilot.config import Settings
from copilot.prometheus_client import fetch_service_metrics
from copilot.webhook import app


def test_fetch_service_metrics_parses_prometheus_response():
    def handler(request: httpx.Request) -> httpx.Response:
        query = request.url.params.get("query", "")
        if "container_memory" in query:
            val = "512.4"
        elif "http_requests_total" in query:
            val = "3.25"
        else:
            val = "4"
        return httpx.Response(
            200,
            json={"status": "success", "data": {"result": [{"value": [1734160000, val]}]}},
        )

    transport = httpx.MockTransport(handler)
    settings = Settings(prometheus_enabled=True, prometheus_url="http://prometheus:9090")

    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            return await fetch_service_metrics("payment-worker", settings=settings, http_client=client)

    summary = asyncio.run(run())
    assert "memory_mb: 512.4" in summary
    assert "http_5xx_rate: 3.25" in summary
    assert "pod_restarts_15m: 4" in summary


def test_alertmanager_webhook_endpoint():
    client = TestClient(app)
    payload = {
        "status": "firing",
        "alerts": [
            {
                "status": "firing",
                "labels": {
                    "alertname": "KubePodCrashLooping",
                    "service": "payment-worker",
                    "env": "production",
                    "severity": "critical",
                },
                "annotations": {
                    "summary": "Pod restarted 5 times",
                    "log_excerpt": "Exit Code 137 OOMKilled",
                },
            }
        ],
    }

    resp = client.post("/webhooks/alertmanager", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["alert"]["service"] == "payment-worker"
    assert "OOMKilled" in body[0]["recommendation"]["root_cause_hypothesis"]
