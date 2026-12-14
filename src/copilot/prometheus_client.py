import logging
import httpx
from copilot.config import Settings

logger = logging.getLogger(__name__)


async def _instant_query(
    client: httpx.AsyncClient,
    base_url: str,
    promql: str,
) -> str | None:
    url = f"{base_url.rstrip('/')}/api/v1/query"
    resp = await client.get(url, params={"query": promql})
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("status") != "success":
        return None
    results = payload.get("data", {}).get("result", [])
    if not results:
        return None
    # Return the first sample's scalar value
    value = results[0].get("value", [None, None])[1]
    return str(value) if value is not None else None


async def fetch_service_metrics(
    service: str,
    settings: Settings,
    http_client: httpx.AsyncClient | None = None,
) -> str:
    """Query live Prometheus metrics (memory, 5xx rate, pod restarts) for the affected service."""
    if not settings.prometheus_enabled:
        return ""

    queries = {
        "memory_mb": f'round(sum(container_memory_working_set_bytes{{pod=~"{service}.*"}}) / 1024 / 1024, 0.1)',
        "http_5xx_rate": f'round(sum(rate(http_requests_total{{service="{service}",status=~"5.."}}[5m])), 0.001)',
        "pod_restarts_15m": f'round(sum(increase(kube_pod_container_status_restarts_total{{pod=~"{service}.*"}}[15m])), 1)',
    }

    owns_client = http_client is None
    client = http_client or httpx.AsyncClient(timeout=httpx.Timeout(settings.prometheus_timeout_seconds))
    lines: list[str] = []

    try:
        for label, promql in queries.items():
            try:
                val = await _instant_query(client, settings.prometheus_url, promql)
                if val is not None:
                    lines.append(f"- {label}: {val}")
            except (httpx.HTTPError, KeyError, ValueError) as exc:
                logger.warning("Prometheus query failed for %s (%s): %s", service, label, exc)
    finally:
        if owns_client:
            await client.aclose()

    return "\n".join(lines) if lines else "No Prometheus samples returned for service."
