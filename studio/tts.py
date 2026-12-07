"""Optional provider-neutral text-to-speech adapters.

The core reel build never requires a TTS provider. Recorded voiceover and
licensed music can be supplied directly; these adapters are opt-in.
"""
from __future__ import annotations
import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path


class TTSError(RuntimeError):
    pass


def _openai_compatible(text, dest, model, base_url=None, voice="alloy", api_key=None, timeout=300):
    if not model:
        raise TTSError("TTS model is required")
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise TTSError("OPENAI_API_KEY is required for openai-compatible TTS")
    base = (base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    payload = {"model": model, "input": text, "voice": voice or "alloy", "response_format": "wav"}
    request = urllib.request.Request(
        base + "/audio/speech",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read()
    except urllib.error.HTTPError as exc:
        raise TTSError(f"TTS provider returned HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError) as exc:
        raise TTSError("TTS provider unavailable") from None
    if not data:
        raise TTSError("TTS provider returned empty audio")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return dest


def _command(text, dest, command):
    if not command:
        raise TTSError("A command template is required for command TTS")
    import shlex
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    argv = []
    for token in shlex.split(command):
        token = token.replace("{text}", text).replace("{output}", str(dest))
        argv.append(token)
    subprocess.run(argv, check=True)
    if not dest.is_file() or not dest.stat().st_size:
        raise TTSError("Command TTS did not produce audio")
    return dest


def synthesize(kind, text, dest, model=None, base_url=None, voice=None, api_key=None, command=None):
    if kind in ("openai", "openai-compatible"):
        return _openai_compatible(text, dest, model, base_url=base_url, voice=voice, api_key=api_key)
    if kind == "command":
        return _command(text, dest, command)
    raise TTSError("Unsupported TTS provider: " + str(kind))