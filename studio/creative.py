"""Creative agent-authored rendering through Reeler's full Blender v2 engine.

This path deliberately does not use `reel.plan_script`, title-card templates,
style packs, shot-count limits, copy truncation, or examples as creative limits.
Only capabilities supported by `studio.director` / `studio.spec` are accepted.
"""
from __future__ import annotations

import json
from pathlib import Path

from studio.director import execute
from studio.planner import compile_project, validate_response


def render_creative_prompt(
    prompt: str,
    out: Path,
    provider,
    blender: str = "blender",
    device: str = "CPU",
    ffmpeg: str = "ffmpeg",
) -> Path:
    """Ask a configured AI provider to invent + validate, then render Blender output."""
    if not isinstance(prompt, str) or not prompt.strip(): raise ValueError("prompt required")
    out = Path(out).absolute()
    if out.exists(): raise FileExistsError(f"Output exists: {out}")
    source = out.with_name(out.name + "-source")
    if source.exists(): raise FileExistsError(f"Output exists: {source}")
    out.parent.mkdir(parents=True, exist_ok=True)
    compile_project(prompt, provider, source)
    execute(source, out, blender=blender, device=device, ffmpeg=ffmpeg)
    return out


def render_creative_response(
    response_path: Path,
    out: Path,
    blender: str = "blender",
    device: str = "CPU",
    ffmpeg: str = "ffmpeg",
) -> Path:
    """Render an agent-authored `{brief,production,assets}` response into fresh outputs.

    The agent invents content. Reeler validates deterministic schema/capability
    contracts and executes supported native Blender operations; it does not
    invent unsupported renderer features or silently substitute generated video.
    """
    response_path = Path(response_path)
    out = Path(out).absolute()
    if out.exists(): raise FileExistsError(f"Output exists: {out}")
    source = out.with_name(out.name + "-source")
    if source.exists(): raise FileExistsError(f"Output exists: {source}")
    response = json.loads(response_path.read_text())
    if not isinstance(response, dict): raise ValueError("Creative response must be an object")
    brief = response.get("brief")
    if not isinstance(brief, dict) or not str(brief.get("prompt", "")).strip():
        raise ValueError("brief.prompt required")
    prompt = str(brief["prompt"])
    request = {"prompt": prompt}
    source.mkdir(parents=True)
    try:
        validate_response(request, response, source)
    except Exception:
        # Validation failure leaves no misleading rendered output; diagnostics are raised to caller.
        if source.exists():
            import shutil
            shutil.rmtree(source, ignore_errors=True)
        raise
    execute(source, out, blender=blender, device=device, ffmpeg=ffmpeg)
    return out
