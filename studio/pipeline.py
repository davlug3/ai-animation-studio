"""Prompt-to-preview director pipeline.

This module is the creative front-end for the Blender execution engine. It is
deterministic by default and provider-neutral when an AI adapter is supplied.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

from . import reel
from .providers import create_provider

CLASSIFICATION_TYPES = ("artistic", "factful", "fiction", "scientific", "hybrid")

STYLE_PACKS = {
    "clean-explainer": {
        "palette": ["#0b1020", "#1d4ed8", "#22c55e", "#f8fafc"],
        "type": "bold sans",
        "motion": "restrained pop and slide",
        "camera": "locked 9:16 with slow push",
        "texture": "flat emissive panels",
    },
    "editorial": {
        "palette": ["#111111", "#f5f0e6", "#d97706", "#1f2937"],
        "type": "serif headline",
        "motion": "deliberate cuts",
        "camera": "locked with subtle drift",
        "texture": "paper and ink",
    },
    "cinematic": {
        "palette": ["#05070d", "#0f766e", "#f59e0b", "#e5e7eb"],
        "type": "condensed sans",
        "motion": "slow parallax",
        "camera": "shallow depth and slow dolly",
        "texture": "soft practical light",
    },
}

ROLE_VISUALS = {
    "hook": "high-contrast accent bar and one bold claim",
    "point": "single idea card with a simple diagram",
    "cta": "clear action card with accent underline",
}


def _provider_generate(provider, task, payload):
    request = {"task": task, "prompt": payload["prompt"], "output_schema": payload["schema"]}
    data = provider.generate(request)
    if not isinstance(data, dict):
        raise ValueError("provider must return an object")
    return data


def classify_prompt(prompt: str, provider=None) -> dict:
    text = prompt.lower()
    scores = {name: 0.0 for name in CLASSIFICATION_TYPES}
    rules = {
        "artistic": ("art", "design", "mood", "visual", "poem", "story", "cinematic"),
        "factful": ("news", "report", "history", "fact", "data", "review", "guide"),
        "fiction": ("fiction", "character", "scene", "dialogue", "story", "fantasy", "drama"),
        "scientific": ("science", "study", "research", "physics", "biology", "chemistry", "data"),
        "hybrid": ("explain", "explainer", "tutorial", "how", "why"),
    }
    for name, words in rules.items():
        weight = 3.0 if name == "scientific" else 2.0
        scores[name] += sum(weight for word in words if word in text)
    scores["hybrid"] += 0.5
    best = max(scores, key=scores.get)
    confidence = round(min(0.95, 0.35 + scores[best] * 0.08), 2)
    rationale = f"keyword and intent heuristic selected {best}"
    if provider:
        try:
            data = _provider_generate(provider, "classify_video", {
                "prompt": prompt,
                "schema": {"type": "object", "properties": {"type": {"enum": list(CLASSIFICATION_TYPES)}, "confidence": {"type": "number"}, "rationale": {"type": "string"}}},
            })
            if data.get("type") in CLASSIFICATION_TYPES:
                best = data["type"]
                confidence = float(data.get("confidence", confidence))
                rationale = str(data.get("rationale", rationale))
        except Exception:
            pass
    return {"type": best, "confidence": confidence, "rationale": rationale}


def build_research(prompt: str, classification: dict, provider=None) -> dict:
    claims = []
    if classification["type"] in ("factful", "scientific", "hybrid"):
        claims.append({
            "id": "claim-1",
            "text": "Factual claims in the prompt require source verification before publish.",
            "kind": "factual",
            "source": None,
            "approved": False,
        })
    status = "blocked" if claims else "not_required"
    if provider:
        try:
            data = _provider_generate(provider, "research_plan", {
                "prompt": prompt,
                "schema": {"type": "object", "properties": {"claims": {"type": "array"}}},
            })
            if isinstance(data.get("claims"), list):
                claims = data["claims"]
                status = "review"
        except Exception:
            pass
    return {"status": status, "claims": claims}


def build_structure(prompt: str, max_seconds: float) -> dict:
    script = reel.plan_script(prompt, max_seconds=max_seconds)
    beats = []
    for beat in script["beats"]:
        beats.append({
            "id": beat["id"],
            "role": beat["role"],
            "purpose": ROLE_VISUALS.get(beat["role"], "explain one idea"),
            "seconds": beat["seconds"],
        })
    return {"format": "short-form", "beats": beats}


def build_storyboard(structure: dict) -> list:
    panels = []
    for beat in structure["beats"]:
        panels.append({
            "id": f"sb-{beat['id']}",
            "beat": beat["id"],
            "visual": ROLE_VISUALS.get(beat["role"], "single idea card"),
            "camera": "locked 9:16 with slow push",
            "transition": "cut",
            "seconds": beat["seconds"],
        })
    return panels


def build_shotlist(storyboard: list, fps: int) -> list:
    shots = []
    for panel in storyboard:
        shots.append({
            "id": f"shot-{panel['id']}",
            "storyboard": panel["id"],
            "scene": "main",
            "frames": max(1, int(round(panel["seconds"] * fps))),
            "camera": panel["camera"],
            "audio": panel["beat"],
        })
    return shots


def build_audio_plan(script: dict, style: str) -> dict:
    tracks = []
    for beat in script["beats"]:
        if beat.get("vo"):
            tracks.append({"id": f"vo-{beat['id']}", "kind": "voiceover", "beat": beat["id"], "start_s": 0.0, "gain": 1.0, "license": "original", "consent": "script-provided"})
    tracks.append({"id": "music", "kind": "music", "start_s": 0.0, "gain": 0.12, "license": "user-supplied", "consent": "pending"})
    return {"style": style, "tracks": tracks}


def build_rights() -> dict:
    return {"ai_disclosure": True, "voice_consent": None, "third_party": [], "status": "pending"}


def evaluate_gates(project: dict) -> dict:
    research = project.get("research", {})
    rights = project.get("rights", {})
    audio = project.get("audio_plan", {})
    gates = {
        "classification": bool(project.get("classification", {}).get("type")),
        "research": research.get("status") in ("not_required", "approved"),
        "rights": rights.get("status") == "approved",
        "audio": any(t.get("kind") == "voiceover" for t in audio.get("tracks", [])),
        "style": bool(project.get("style_pack")),
    }
    return {"gates": gates, "ready_to_publish": all(gates.values())}


def plan_project(prompt: str, max_seconds: float = 30.0, style: str = "clean-explainer", provider=None) -> dict:
    if not prompt.strip():
        raise ValueError("prompt required")
    if style not in STYLE_PACKS:
        raise ValueError("unknown style pack: " + style)
    classification = classify_prompt(prompt, provider=provider)
    research = build_research(prompt, classification, provider=provider)
    structure = build_structure(prompt, max_seconds)
    script = reel.plan_script(prompt, max_seconds=max_seconds)
    script["_planner"] = "pipeline-heuristic"
    storyboard = build_storyboard(structure)
    shotlist = build_shotlist(storyboard, reel.PROFILES["draft"]["fps"])
    audio_plan = build_audio_plan(script, style)
    project = {
        "schema_version": "1.0",
        "prompt": prompt,
        "classification": classification,
        "research": research,
        "structure": structure,
        "script": script,
        "storyboard": storyboard,
        "shotlist": shotlist,
        "audio_plan": audio_plan,
        "style_pack": style,
        "style": STYLE_PACKS[style],
        "rights": build_rights(),
        "qa": {"visual_approval": "pending"},
    }
    project["qa"].update(evaluate_gates(project))
    return project


def write_project(project: dict, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(project, indent=2) + "\n")
    return path


def build_from_project(project: dict, out: Path, profile: str = "draft", blender: str = "blender", device: str = "CPU", ffmpeg: str = "ffmpeg", max_seconds: float = 30.0, voiceover=None, music=None, tts_provider=None, tts_model=None, tts_base_url=None, tts_voice=None, tts_command=None, music_gain: float = 0.12, probe: bool = True) -> dict:
    out = Path(out)
    result = reel.build_reel(
        project["prompt"], out, profile=profile, blender=blender, device=device,
        ffmpeg_bin=ffmpeg, max_seconds=max_seconds, probe=probe,
        voiceover=voiceover, music=music, tts_provider=tts_provider, tts_model=tts_model,
        tts_base_url=tts_base_url, tts_voice=tts_voice, tts_command=tts_command,
        music_gain=music_gain, script=project["script"])
    project["qa"].update(result["qa"])
    write_project(project, out / "project.json")
    return result


def main():
    parser = argparse.ArgumentParser(prog="studio.pipeline")
    sub = parser.add_subparsers(dest="cmd", required=True)
    plan = sub.add_parser("plan", help="Write a canonical project plan")
    plan.add_argument("--prompt", required=True)
    plan.add_argument("--output", type=Path, required=True)
    plan.add_argument("--max-seconds", type=float, default=30.0)
    plan.add_argument("--style", choices=sorted(STYLE_PACKS), default="clean-explainer")
    plan.add_argument("--provider", choices=["ollama", "openai-compatible"])
    plan.add_argument("--model")
    plan.add_argument("--base-url")
    build = sub.add_parser("build", help="Plan and render a draft preview")
    build.add_argument("--prompt", required=True)
    build.add_argument("--output", type=Path, required=True)
    build.add_argument("--profile", choices=sorted(reel.PROFILES), default="draft")
    build.add_argument("--max-seconds", type=float, default=30.0)
    build.add_argument("--style", choices=sorted(STYLE_PACKS), default="clean-explainer")
    build.add_argument("--blender", default="blender")
    build.add_argument("--device", default="CPU")
    build.add_argument("--ffmpeg", default="ffmpeg")
    build.add_argument("--provider", choices=["ollama", "openai-compatible"])
    build.add_argument("--model")
    build.add_argument("--base-url")
    build.add_argument("--voiceover")
    build.add_argument("--music")
    build.add_argument("--music-gain", type=float, default=0.12)
    build.add_argument("--tts-provider")
    build.add_argument("--tts-model")
    build.add_argument("--tts-base-url")
    build.add_argument("--tts-voice")
    build.add_argument("--tts-command")
    build.add_argument("--no-probe", action="store_true")
    args = parser.parse_args()
    provider = None
    if args.provider and args.model:
        provider = create_provider(args.provider, args.model, args.base_url)
    if args.cmd == "plan":
        project = plan_project(args.prompt, args.max_seconds, args.style, provider)
        print(write_project(project, args.output))
    else:
        project = plan_project(args.prompt, args.max_seconds, args.style, provider)
        result = build_from_project(project, args.output, args.profile, args.blender, args.device, args.ffmpeg, args.max_seconds, args.voiceover, args.music, args.tts_provider, args.tts_model, args.tts_base_url, args.tts_voice, args.tts_command, args.music_gain, not args.no_probe)
        print(json.dumps(result["qa"], indent=2))


if __name__ == "__main__":
    main()