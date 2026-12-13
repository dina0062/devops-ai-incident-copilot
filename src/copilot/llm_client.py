import json
import logging
from pathlib import Path
import httpx
from pydantic import ValidationError

from copilot.config import Settings, get_settings
from copilot.guardrails import enforce_safety_guardrails
from copilot.models import AlertEvent, TriageRecommendation
from copilot.triage import build_triage_prompt, heuristic_triage, load_runbook_snippet

logger = logging.getLogger(__name__)


def _triage_json_schema() -> dict:
    """Strict JSON schema matching TriageRecommendation."""
    return {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "root_cause_hypothesis",
            "confidence",
            "recommended_steps",
            "proposed_command_or_change",
            "risk_level",
            "requires_human_approval",
            "matched_runbook",
        ],
        "properties": {
            "root_cause_hypothesis": {"type": "string"},
            "confidence": {"type": "number"},
            "recommended_steps": {"type": "array", "items": {"type": "string"}},
            "proposed_command_or_change": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "risk_level": {"type": "string", "enum": ["low", "medium", "high"]},
            "requires_human_approval": {"type": "boolean"},
            "matched_runbook": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        },
    }


def _parse_and_guardrail(raw_json_text: str, runbook_name: str | None) -> TriageRecommendation:
    data = json.loads(raw_json_text)
    if data.get("matched_runbook") is None and runbook_name is not None:
        data["matched_runbook"] = runbook_name
    rec = TriageRecommendation.model_validate(data)
    return enforce_safety_guardrails(rec)


async def _call_openai_structured(
    client: httpx.AsyncClient,
    settings: Settings,
    prompt: str,
) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.llm_model,
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": "You output only valid JSON conforming to the requested schema."},
            {"role": "user", "content": prompt},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "triage_recommendation",
                "strict": True,
                "schema": _triage_json_schema(),
            },
        },
    }
    resp = await client.post(url, headers=headers, json=payload)
    resp.raise_for_status()
    body = resp.json()
    return body["choices"][0]["message"]["content"]


async def _call_gemini_structured(
    client: httpx.AsyncClient,
    settings: Settings,
    prompt: str,
) -> str:
    model = settings.llm_model or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    params = {"key": settings.llm_api_key}
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "responseJsonSchema": _triage_json_schema(),
        },
    }
    resp = await client.post(url, params=params, json=payload)
    resp.raise_for_status()
    body = resp.json()
    parts = body["candidates"][0]["content"]["parts"]
    return parts[0]["text"]


async def triage_alert_async(
    alert: AlertEvent,
    runbooks_dir: Path = Path("runbooks"),
    settings: Settings | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> TriageRecommendation:
    """Run LLM triage with structured JSON parsing and deterministic fallback on failure."""
    cfg = settings or get_settings()
    provider = cfg.llm_provider.lower().strip()

    if provider == "heuristic" or not cfg.llm_api_key:
        return heuristic_triage(alert, runbooks_dir=runbooks_dir)

    rb_name, rb_text = load_runbook_snippet(runbooks_dir, alert.alert_name)
    prompt = build_triage_prompt(alert, rb_name, rb_text)

    timeout = httpx.Timeout(cfg.llm_timeout_seconds)
    owns_client = http_client is None
    client = http_client or httpx.AsyncClient(timeout=timeout)

    try:
        if provider == "openai":
            raw_text = await _call_openai_structured(client, cfg, prompt)
        elif provider == "gemini":
            raw_text = await _call_gemini_structured(client, cfg, prompt)
        else:
            logger.warning("Unknown LLM_PROVIDER=%s; falling back to heuristic triage", provider)
            return heuristic_triage(alert, runbooks_dir=runbooks_dir)

        return _parse_and_guardrail(raw_text, rb_name)

    except (
        httpx.TimeoutException,
        httpx.HTTPError,
        json.JSONDecodeError,
        ValidationError,
        KeyError,
        IndexError,
    ) as exc:
        logger.warning(
            "LLM triage failed (%s: %s); falling back to heuristic triage",
            type(exc).__name__,
            exc,
        )
        return heuristic_triage(alert, runbooks_dir=runbooks_dir)
    finally:
        if owns_client:
            await client.aclose()
