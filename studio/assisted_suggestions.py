"""Optional AI-generated setup suggestions for assisted sessions.

The assisted workflow is fully usable without a provider. This module only adds
a convenience layer: when a text-capable provider is configured locally, it asks
for editable starting points for the setup form. It never returns raw API keys,
never grants approval, and never writes a session.
"""
from __future__ import annotations

import json
import os
from typing import Any, Callable

from .providers import ProviderError, generate_json
from .secrets import get_base_url, get_key, list_status

FOCUSES = {
    "briefs": "complete editable briefs",
    "styles": "short visual-style names",
    "hooks": "opening hook directions",
    "audiences": "specific audience lines",
    "constraints": "production, safety, and rights constraints",
}

SMALL_MODELS = {
    "kilo": "kilo-auto/small",
    "openai": "gpt-5-nano",
    "claude": "claude-haiku-4.6",
    "ollama": "llama3.2",
}

SUPPORTED = ("kilo", "openai", "claude", "ollama")
MAX_BRIEF = 4000
MAX_TEXT = 400
MAX_ITEMS = 8
DEFAULT_COUNT = 6

SYSTEM_PROMPT = (
    "You are a concise creative director for short-form video production. "
    "You propose editable starting points for a human to review. "
    "Never claim that a suggestion is approved, fact-checked, rights-cleared, "
    "or ready to publish. Return exactly one JSON object and no prose."
)


def _clean(value: Any, limit: int) -> str:
    if value is None:
        return ""
    text = " ".join(str(value).split())
    return text[:limit]


def _bounded_int(value: Any, default: int, low: int, high: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    return max(low, min(high, number))


def _focus(value: Any) -> str:
    focus = _clean(value, 30).lower() or "briefs"
    if focus not in FOCUSES:
        raise ValueError("Unknown suggestion focus: " + focus)
    return focus


def _model(provider: str, models: list[str]) -> str:
    preferred = SMALL_MODELS.get(provider, "")
    if preferred and (not models or preferred in models):
        return preferred
    for candidate in models:
        lowered = candidate.lower()
        if any(token in lowered for token in ("nano", "small", "haiku", "flash", "mini")):
            return candidate
    return models[0] if models else preferred or "llama3.2"


def _choice() -> dict | None:
    """Pick the first configured text provider without revealing its key."""
    providers = list_status().get("providers", {})
    for provider in SUPPORTED:
        entry = providers.get(provider, {})
        if not entry.get("hasKey"):
            continue
        key = get_key(provider) or next(
            (os.getenv(name) for name in entry.get("env", []) if os.getenv(name)), ""
        )
        if provider != "ollama" and not key:
            continue
        return {
            "provider": provider,
            "name": entry.get("name") or provider,
            "model": _model(provider, entry.get("models") or []),
            "base_url": None if provider == "ollama" else get_base_url(provider),
            "api_key": "" if provider == "ollama" else key,
        }
    return None


def provider_status() -> dict:
    """Return a safe, key-free summary for the suggestion UI."""
    choice = _choice()
    if not choice:
        return {
            "configured": False,
            "provider": None,
            "name": "",
            "model": "",
            "supported": list(SUPPORTED),
        }
    return {
        "configured": True,
        "provider": choice["provider"],
        "name": choice["name"],
        "model": choice["model"],
        "supported": list(SUPPORTED),
    }


def _request(payload: dict) -> dict:
    brief = _clean(payload.get("brief") or payload.get("prompt"), MAX_BRIEF)
    if not brief:
        raise ValueError("A brief is required for AI suggestions.")
    focus = _focus(payload.get("focus"))
    return {
        "brief": brief,
        "focus": focus,
        "focus_description": FOCUSES[focus],
        "style": _clean(payload.get("style"), MAX_TEXT),
        "duration_seconds": _bounded_int(payload.get("duration_seconds"), 30, 1, 3600),
        "aspect_ratio": _clean(payload.get("aspect_ratio"), 20) or "9:16",
        "output_type": _clean(payload.get("output_type"), 40) or "video",
        "app": _clean(payload.get("app"), 40) or "external AI",
        "count": _bounded_int(payload.get("count"), DEFAULT_COUNT, 3, MAX_ITEMS),
    }


def _prompt(request: dict) -> str:
    focus = request["focus"]
    rules = [
        "Only include fields that apply to the requested focus.",
        "For briefs, 'prompt' must be a complete standalone brief. Include audience, goal, platform, length, tone, factual status, and constraints. Do not invent facts, names, quotes, or statistics.",
        "For styles, fill 'style' with a short name.",
        "For hooks, audiences, and constraints, fill 'prompt' with one sentence that can be appended to a brief.",
        "Keep every item editable and specific to the supplied context.",
        "Do not include approval, rights, fact-check, or release language.",
    ]
    return (
        f"Create {request['count']} {request['focus_description']} for this assisted video session. "
        'Return {"items":[{"label":"...","detail":"...","prompt":"...","style":"...",'
        '"duration_seconds":30,"aspect_ratio":"9:16","output_type":"video"}]}. '
        + " ".join(rules)
        + " Context: "
        + json.dumps(request, separators=(",", ":"))
    )


def _normalize(data: Any, focus: str) -> list[dict]:
    if isinstance(data, list):
        raw = data
    elif isinstance(data, dict):
        raw = data.get("items") or data.get("suggestions") or []
        if isinstance(raw, dict):
            raw = [raw]
    else:
        raw = []
    if not isinstance(raw, list):
        return []

    items: list[dict] = []
    for index, item in enumerate(raw[:MAX_ITEMS]):
        if isinstance(item, str):
            label = _clean(item, 80)
            detail = ""
            prompt = _clean(item, MAX_BRIEF) if focus != "styles" else ""
            style = _clean(item, MAX_TEXT) if focus == "styles" else ""
            duration = None
            aspect = ""
            output_type = ""
        elif isinstance(item, dict):
            label = _clean(item.get("label") or item.get("title"), 80)
            detail = _clean(item.get("detail") or item.get("description"), MAX_TEXT)
            prompt = _clean(item.get("prompt"), MAX_BRIEF)
            style = _clean(item.get("style"), MAX_TEXT)
            duration = item.get("duration_seconds") or item.get("duration")
            aspect = _clean(item.get("aspect_ratio") or item.get("aspect"), 20)
            output_type = _clean(item.get("output_type") or item.get("outputType"), 40)
        else:
            continue
        if not (label or prompt or style or detail):
            continue
        if not label:
            label = _clean(prompt or style or detail, 80)
        duration_value = None
        if duration not in (None, ""):
            duration_value = _bounded_int(duration, 30, 1, 3600)
        mode = "append" if focus in ("hooks", "audiences", "constraints") else "replace"
        items.append(
            {
                "id": f"ai-{focus}-{index}",
                "label": label,
                "detail": detail,
                "prompt": prompt,
                "style": style,
                "duration": duration_value,
                "aspect": aspect,
                "outputType": output_type,
                "mode": mode,
            }
        )
    return items


def suggest(payload: dict | None = None, generator: Callable[..., dict] | None = None) -> dict:
    """Return AI suggestions or a safe, non-blocking failure result.

    ``generator`` is injectable for tests. It receives the same keyword arguments
    as :func:`studio.providers.generate_json`.
    """
    payload = payload or {}
    if not isinstance(payload, dict):
        raise ValueError("Suggestion request must be a JSON object.")
    request = _request(payload)
    choice = _choice()
    if not choice:
        return {
            "ok": False,
            "code": "no_provider",
            "message": (
                "AI suggestions need a configured text provider. Open Settings to add "
                "a key, or use the local suggestion library."
            ),
            "supported": list(SUPPORTED),
        }

    call = generator or generate_json
    try:
        data = call(
            kind=choice["provider"],
            model=choice["model"],
            system=SYSTEM_PROMPT,
            user=_prompt(request),
            base_url=choice["base_url"],
            api_key=choice["api_key"],
            timeout=60,
            max_tokens=1800,
        )
    except (ProviderError, ValueError, OSError) as exc:
        message = (
            str(exc)[:240]
            if isinstance(exc, ProviderError)
            else "The configured provider could not generate suggestions."
        )
        return {
            "ok": False,
            "code": "provider_error",
            "message": message,
            "provider": choice["provider"],
            "model": choice["model"],
        }

    items = _normalize(data, request["focus"])
    if not items:
        return {
            "ok": False,
            "code": "empty",
            "message": "The provider returned no usable suggestions. Try again or use the local library.",
            "provider": choice["provider"],
            "model": choice["model"],
        }
    return {
        "ok": True,
        "source": "ai",
        "provider": choice["provider"],
        "model": choice["model"],
        "focus": request["focus"],
        "items": items,
        "warnings": [
            "AI suggestions are editable drafts. Review them before creating a session; they are not approval."
        ],
    }
