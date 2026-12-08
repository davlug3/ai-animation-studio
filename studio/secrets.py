"""Local, gitignored API key store for AI providers.

Keys are persisted under ``output/secrets.json`` (already gitignored) so they
survive server restarts without being committed. Only masked key status is ever
returned over HTTP; the raw key never leaves the local server process.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

SECRETS_PATH = Path(os.getenv("REELER_SECRETS_PATH", "output/secrets.json"))

# Provider metadata for the settings UI. ``env`` lists the environment variable
# the provider also reads as a fallback; ``base_url`` is the default endpoint.
PROVIDERS: dict[str, dict] = {
    "openai": {
        "name": "OpenAI / ChatGPT",
        "env": ["OPENAI_API_KEY"],
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-5", "gpt-5-nano", "gpt-4o", "gpt-4o-mini"],
        "auth": "bearer",
    },
    "claude": {
        "name": "Anthropic / Claude",
        "env": ["ANTHROPIC_API_KEY"],
        "base_url": "https://api.anthropic.com/v1",
        "models": ["claude-opus-4.6", "claude-sonnet-4.6", "claude-haiku-4.6"],
        "auth": "x-api-key",
    },
    "google": {
        "name": "Google / Gemini / Veo",
        "env": ["GOOGLE_API_KEY", "GEMINI_API_KEY"],
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "models": ["gemini-2.5-pro", "gemini-2.5-flash", "veo-3.1-generate-preview"],
        "auth": "x-goog-api-key",
    },
    "runway": {
        "name": "Runway",
        "env": ["RUNWAYML_API_SECRET", "RUNWAY_API_KEY"],
        "base_url": "https://api.dev.runwayml.com",
        "models": ["gen4_turbo", "gemini_omni_flash"],
        "auth": "bearer",
    },
    "kilo": {
        "name": "Kilo Gateway",
        "env": ["KILO_API_KEY", "KILOCODE_API_KEY"],
        "base_url": "https://ai-gateway.kilo.ai/api/v1",
        "models": [
            "kilo-auto/frontier",
            "kilo-auto/efficient",
            "kilo-auto/small",
            "anthropic/claude-sonnet-4.6",
            "openai/gpt-5",
            "google/gemini-3-pro-preview",
        ],
        "auth": "bearer",
    },
    "ollama": {
        "name": "Ollama (local)",
        "env": ["OLLAMA_HOST"],
        "base_url": "http://127.0.0.1:11434",
        "models": [],
        "auth": "none",
    },
}

ORDER = ["kilo", "openai", "claude", "google", "runway", "ollama"]


def _load() -> dict[str, dict]:
    try:
        data = json.loads(SECRETS_PATH.read_text())
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def _save(data: dict[str, dict]) -> None:
    SECRETS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = SECRETS_PATH.with_name(SECRETS_PATH.name + ".tmp-" + os.urandom(8).hex())
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(SECRETS_PATH)


def get_key(provider: str) -> Optional[str]:
    """Return the raw stored key for a provider, or None."""
    return _load().get(provider, {}).get("key")


def get_base_url(provider: str) -> str:
    """Return the configured base URL for a provider, falling back to its default."""
    data = _load().get(provider, {})
    if data.get("base_url"):
        return data["base_url"]
    return PROVIDERS.get(provider, {}).get("base_url", "")


def set_key(provider: str, key: str, base_url: Optional[str] = None) -> None:
    """Persist a key (and optional base URL) for a provider."""
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")
    data = _load()
    entry = data.get(provider, {})
    entry["key"] = key
    if base_url is not None:
        entry["base_url"] = base_url
    data[provider] = entry
    _save(data)


def delete_key(provider: str) -> None:
    """Remove a stored key for a provider."""
    data = _load()
    if provider in data:
        del data[provider]
        _save(data)


def mask_key(key: Optional[str]) -> str:
    """Return a masked representation of a key (last 4 chars only)."""
    if not key:
        return ""
    visible = key[-4:]
    return "•" * max(0, len(key) - 4) + visible


def list_status() -> dict:
    """Return masked key status for every provider (no raw keys)."""
    data = _load()
    out: dict[str, dict] = {}
    for pid in ORDER:
        meta = PROVIDERS[pid]
        entry = data.get(pid, {})
        env_key = next((os.getenv(name, "") for name in meta["env"] if os.getenv(name)), "")
        key = entry.get("key") or env_key
        out[pid] = {
            "name": meta["name"],
            "hasKey": bool(key),
            "maskedKey": mask_key(key) if key else "",
            "baseUrl": entry.get("base_url") or meta["base_url"],
            "auth": meta["auth"],
            "models": meta["models"],
            "env": meta["env"],
        }
    return {"providers": out, "order": ORDER}
