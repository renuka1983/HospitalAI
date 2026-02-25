"""Trigger-based AI insights generation using OpenAI-compatible chat completions."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict

import httpx

from config.settings import settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _fallback_payload(reason: str, module_name: str) -> Dict[str, Any]:
    return {
        "module_name": module_name,
        "insights": [
            "AI insight generation is configured as trigger-only and is currently unavailable.",
            f"Reason: {reason}",
        ],
        "recommendations": [
            "Add OPENAI_API_KEY to .env and restart backend.",
            "Provide focused module context while triggering to get better recommendations.",
        ],
        "next_best_actions": [
            "Validate key KPIs in this module.",
            "Prioritize high-risk/high-impact records for immediate review.",
        ],
        "model": "not_configured",
        "generated_at": _now_iso(),
        "source": "fallback",
    }


def _parse_json_response(content: str) -> Dict[str, Any]:
    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    return {}


async def generate_ai_insights(module_name: str, module_title: str, user_prompt: str = "", context: Dict[str, Any] | None = None) -> Dict[str, Any]:
    context = context or {}
    if not settings.openai_api_key:
        return _fallback_payload("OPENAI_API_KEY is missing.", module_name)

    system_prompt = (
        "You are a hospital analytics copilot. Return ONLY valid JSON with keys: "
        "insights (array of short strings), recommendations (array), next_best_actions (array). "
        "Keep each bullet concise and actionable for clinicians/ops users."
    )

    user_payload = {
        "module_name": module_name,
        "module_title": module_title,
        "triggered_by_user": True,
        "user_prompt": user_prompt or "",
        "context": context,
    }

    url = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
    body = {
        "model": settings.openai_model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload)},
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=settings.openai_timeout_seconds) as client:
            res = await client.post(url, headers=headers, json=body)
            res.raise_for_status()
            payload = res.json()
            content = (
                (((payload.get("choices") or [{}])[0].get("message") or {}).get("content"))
                or "{}"
            )
            parsed = _parse_json_response(content)
            return {
                "module_name": module_name,
                "insights": parsed.get("insights", []),
                "recommendations": parsed.get("recommendations", []),
                "next_best_actions": parsed.get("next_best_actions", []),
                "model": settings.openai_model,
                "generated_at": _now_iso(),
                "source": "openai",
            }
    except Exception as exc:
        return _fallback_payload(str(exc), module_name)
