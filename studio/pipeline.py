"""Prompt-to-preview director pipeline.

This module is the creative front-end for the Blender execution engine. It is
deterministic by default and provider-neutral when an AI adapter is supplied.
"""
from __future__ import annotations
import argparse
import copy
import json
import re
import shutil
from pathlib import Path

from . import reel
from .providers import create_provider
from .planner import CommandProvider
from .video_providers import create_video_provider
from .context import default_context, sync_context
from .mockups import create_mockups, create_ai_mockups
from .provider_registry import provider_for_stage, load_provider_registry, video_provider_for_stage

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


def build_research(prompt: str, classification: dict, provider=None, use_web: bool = False) -> dict:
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
    if use_web:
        from .research import research_topic
        return research_topic(prompt, max_sources=5)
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


def build_structure(prompt: str, max_seconds: float, script: dict | None = None) -> dict:
    source = script or reel.plan_script(prompt, max_seconds=max_seconds)
    beats = []
    for beat in source["beats"]:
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
            "visual": ROLE_VISUALS.get(beat["role"], "single idea card") + ("; diagram" if beat["role"] == "point" else "; accent" if beat["role"] == "hook" else "; text"),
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
            tracks.append({"id": f"vo-{beat['id']}", "kind": "voiceover", "beat": beat["id"], "start_s": 0.0, "gain": 1.0, "license": "original", "consent": "script-provided", "ducking": {"target": "music", "amount_db": -12}})
    tracks.append({"id": "music", "kind": "music", "start_s": 0.0, "gain": 0.12, "license": "user-supplied", "consent": "pending", "loop": True})
    tracks.append({"id": "ambience", "kind": "ambience", "start_s": 0.0, "gain": 0.08, "license": "user-supplied", "consent": "pending", "loop": True})
    for beat in script["beats"]:
        tracks.append({"id": f"foley-{beat['id']}", "kind": "foley", "beat": beat["id"], "start_s": 0.0, "gain": 0.3, "license": "original", "consent": "script-provided"})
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
        "visual": project.get("qa", {}).get("visual_approval") == "approved",
    }
    return {"gates": gates, "ready_to_publish": all(gates.values())}


def approve_project(project: dict, research: bool = False, rights: bool = False, visual: bool = False) -> dict:
    if research:
        claims = project["research"].get("claims", [])
        can_approve = all(claim.get("source") or claim.get("kind") == "opinion" for claim in claims) if claims else True
        project["research"]["status"] = "approved" if can_approve else "review"
        for claim in claims:
            claim["approved"] = can_approve and bool(claim.get("source") or claim.get("kind") == "opinion")
    if rights:
        project["rights"]["status"] = "approved"
        if not project["rights"].get("third_party"):
            project["rights"]["voice_consent"] = "script-provided"
    if visual:
        project["qa"]["visual_approval"] = "approved"
    project["qa"].update(evaluate_gates(project))
    return project


def critique_project(project: dict, qa: dict | None = None) -> dict:
    qa = qa or project.get("qa", {})
    issues = []
    for name, passed in qa.get("gates", {}).items():
        if not passed:
            issues.append(f"gate failed: {name}")
    for violation in (qa.get("safe_area") or {}).get("violations", []):
        issues.append(f"safe area: {violation.get('shot')}: {violation.get('issue')}")
    for warning in qa.get("text_warnings", []):
        issues.append(f"text: {warning}")
    for issue in (qa.get("audio_sync") or {}).get("issues", []):
        issues.append(f"audio sync: {issue}")
    for blocker in qa.get("release_blockers", []):
        issues.append(f"release: {blocker}")
    if qa.get("audio") == "missing":
        issues.append("audio: missing")
    return {"issues": issues, "ready_to_publish": qa.get("ready_to_publish", False)}


def _shorten_on_screen(text: str, max_len: int) -> str:
    max_len = max(4, max_len)
    if len(text) <= max_len:
        return text
    words = text.split()
    while len(words) > 1 and len(" ".join(words)) > max_len:
        words.pop()
    result = " ".join(words)
    if len(result) > max_len:
        result = result[:max_len - 1].rstrip(" ,.;:") + "…"
    return result


def _revise_safe_area(project: dict, qa: dict) -> tuple[dict, list]:
    revised = copy.deepcopy(project)
    changes = []
    violations = (qa.get("safe_area") or {}).get("violations", [])
    for violation in violations:
        if violation.get("issue") not in ("outside horizontal safe area", "outside vertical safe area", "text small for mobile readability"):
            continue
        shot = str(violation.get("shot", ""))
        beat_id = shot.removeprefix("beat_")
        for beat in revised["script"]["beats"]:
            if beat.get("id") != beat_id:
                continue
            original = str(beat.get("on_screen", ""))
            if original.strip().lower() == "end with a cta":
                updated = "Use a CTA"
            else:
                updated = _shorten_on_screen(original, max(4, len(original) - 4))
            if updated and updated != original:
                beat["on_screen"] = updated
                changes.append({"beat": beat_id, "before": original, "after": updated, "issue": violation.get("issue")})
            break
    revised["qa"]["visual_approval"] = "pending"
    return revised, changes


def _rendered_issues(project: dict, qa: dict) -> list:
    merged = dict(qa)
    merged["gates"] = project.get("qa", {}).get("gates", {})
    return critique_project(project, merged)["issues"]


def _shot_bounds(qa: dict, shot: str, object_name: str) -> dict:
    for shot_entry in (qa.get("safe_area") or {}).get("shots", []):
        if shot_entry.get("shot") == shot:
            obj = shot_entry.get("objects", {}).get(object_name, {})
            return {k: obj.get(k) for k in ("x_min", "x_max", "y_min", "y_max", "height_fraction", "width_fraction")}
    return {}


def _copy_shot_frame(source_dir: Path, shot: str, dest: Path):
    shot_dir = source_dir / "render" / shot
    frames = sorted(shot_dir.glob("*.png")) if shot_dir.is_dir() else []
    if not frames:
        return False
    frame = frames[len(frames) // 2]
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(frame, dest)
    return True


def _publish_improve_review(dest: Path, baseline_dir: Path, current_dir: Path, baseline_qa: dict, current_qa: dict, history: list, shot: str = "beat_p3", object_name: str = "t_p3") -> Path:
    review = dest / "review"
    review.mkdir(parents=True, exist_ok=True)
    comparison = review / "comparison"
    comparison.mkdir(exist_ok=True)
    baseline_frame = comparison / "baseline-p3.png"
    current_frame = comparison / "current-p3.png"
    _copy_shot_frame(baseline_dir, shot, baseline_frame)
    _copy_shot_frame(current_dir, shot, current_frame)
    current_video = f"../{current_dir.name}/production.captioned.mp4"
    scene = f"../{current_dir.name}/render/{shot}/scene.blend"
    before = _shot_bounds(baseline_qa, shot, object_name)
    after = _shot_bounds(current_qa, shot, object_name)
    safe = (current_qa.get("safe_area") or {}).get("safe_area", {})
    remaining = _rendered_issues(json.loads((current_dir / "project.json").read_text()), current_qa)
    data = {
        "status": "pending_visual_approval",
        "shot": shot,
        "object": object_name,
        "before": before,
        "after": after,
        "remaining_issues": remaining,
        "history": history,
        "media": {"video": current_video, "baseline_frame": "comparison/baseline-p3.png" if baseline_frame.is_file() else None, "current_frame": "comparison/current-p3.png" if current_frame.is_file() else None, "scene": scene},
    }
    (dest / "review.json").write_text(json.dumps(data, indent=2) + "\n")
    html = f"""<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Rendered improvement review</title></head>
<body><h1>Rendered improvement review</h1><p>Bounded revision; baseline preserved; visual approval pending.</p>
<h2>Completed master</h2><video controls loop preload=\"metadata\" src=\"{current_video}\" onloadedmetadata=\"this.playbackRate=0.5\"></video>
<h2>Previous / current `{shot}`</h2>
<figure><img src=\"comparison/baseline-p3.png\" alt=\"Baseline shot\"><figcaption>Previous</figcaption></figure>
<figure><img src=\"comparison/current-p3.png\" alt=\"Revised shot\"><figcaption>Revised</figcaption></figure>
<h2>Measured QA</h2><ul>
<li>Remaining issues: {len(remaining)}</li><li>Safe area: {json.dumps(safe)}</li><li>Before: {json.dumps(before)}</li><li>After: {json.dumps(after)}</li>
<li>Audio: {current_qa.get('audio')}</li><li>Render: {current_qa.get('status')}</li></ul></body></html>"""
    (review / "index.html").write_text(html)
    return review / "index.html"


def improve_rendered_project(project_path, dest, max_iterations: int = 3, profile="draft", blender="blender", device="CPU", ffmpeg="ffmpeg", max_seconds: float = 30.0, voiceover=None, music=None, tts_provider=None, tts_model=None, tts_base_url=None, tts_voice=None, tts_command=None, music_gain: float = 0.12, probe: bool = True, video_provider=None) -> dict:
    project_path = Path(project_path).resolve()
    dest = Path(dest)
    if max_iterations < 1:
        raise ValueError("max_iterations must be at least 1")
    if dest.exists():
        raise FileExistsError(f"Output exists: {dest}")
    baseline_project = json.loads(project_path.read_text())
    baseline_dir = project_path.parent
    baseline_qa_path = baseline_dir / "qa_report.json"
    baseline_qa = json.loads(baseline_qa_path.read_text()) if baseline_qa_path.is_file() else baseline_project.get("qa", {})
    current = copy.deepcopy(baseline_project)
    current["qa"]["visual_approval"] = "pending"
    current["script"].pop("_warnings", None)
    dest.mkdir(parents=True)
    history = []
    rendered = None
    current_qa = baseline_qa
    inferred_voiceover = voiceover or ((baseline_dir / "audio" / "voiceover.wav") if (baseline_dir / "audio" / "voiceover.wav").is_file() else None)
    inferred_music = music or ((baseline_dir / "audio" / "music.wav") if (baseline_dir / "audio" / "music.wav").is_file() else None)
    for iteration in range(1, max_iterations + 1):
        iteration_dir = dest / f"iteration-{iteration}"
        current["script"].pop("_warnings", None)
        result = build_from_project(
            current, iteration_dir, profile=profile, blender=blender, device=device, ffmpeg=ffmpeg,
            max_seconds=max_seconds, voiceover=inferred_voiceover, music=inferred_music,
            tts_provider=tts_provider, tts_model=tts_model, tts_base_url=tts_base_url,
            tts_voice=tts_voice, tts_command=tts_command, music_gain=music_gain,
            probe=probe, video_provider=video_provider)
        rendered = json.loads((iteration_dir / "project.json").read_text())
        current_qa = json.loads((iteration_dir / "qa_report.json").read_text())
        rendered["qa"].update(evaluate_gates(rendered))
        issues = _rendered_issues(rendered, current_qa)
        auto_fixable = [issue for issue in issues if issue.startswith("safe area")]
        history.append({"iteration": iteration, "issues": issues, "auto_fixable": auto_fixable, "output": str(iteration_dir)})
        if not auto_fixable:
            break
        if iteration == max_iterations:
            break
        current, changes = _revise_safe_area(rendered, current_qa)
        history[-1]["changes"] = changes
        if not changes:
            break
    assert rendered is not None
    current_dir = dest / f"iteration-{len(history)}"
    review_path = _publish_improve_review(dest, baseline_dir, current_dir, baseline_qa, current_qa, history)
    remaining = _rendered_issues(rendered, current_qa)
    return {"out": str(dest), "final": str(current_dir), "review": str(review_path), "history": history, "remaining_issues": remaining}


def plan_script_llm(prompt: str, provider, max_seconds: float = 30.0) -> dict:
    """Shared pipeline alias for optional AI-authored five-shot scripts."""
    return reel.plan_script_llm(prompt, provider, max_seconds=max_seconds)


def _script_with_provider(prompt: str, provider=None, max_seconds: float = 30.0) -> dict:
    if not provider:
        script = reel.plan_script(prompt, max_seconds=max_seconds)
        script["_planner"] = "pipeline-heuristic"
        return script
    try:
        script = reel.plan_script_llm(prompt, provider, max_seconds=max_seconds)
        script["_planner"] = "provider"
        script["_planner_provider"] = type(provider).__name__
    except Exception as exc:
        # Optional small/local models must not break deterministic production; never persist provider error details.
        script = reel.plan_script(prompt, max_seconds=max_seconds)
        script["_planner"] = "heuristic-fallback"
        script["_planner_error"] = type(exc).__name__
    return script


def render_shot(project: dict, shot_id: str, out: Path, profile="draft", blender="blender", device="CPU", ffmpeg="ffmpeg", max_seconds: float = 30.0, voiceover=None, music=None, probe: bool = True, transcription_command=None) -> dict:
    """Render one script beat/shot to a fresh directory, preserving the source project."""
    normalized = shot_id.removeprefix("beat_").removeprefix("shot_").removeprefix("shot-sb-").removeprefix("sb-")
    source_beats = project["script"]["beats"]
    matches = [b for b in source_beats if b.get("id") == normalized or f"shot-{b.get('id')}" == shot_id or f"beat_{b.get('id')}" == shot_id or f"sb-{b.get('id')}" == shot_id]
    if len(matches) != 1:
        raise ValueError("Unknown or ambiguous shot: " + shot_id)
    beat = copy.deepcopy(matches[0]); beat_id = beat["id"]
    single = copy.deepcopy(project)
    single["script"]["beats"] = [beat]
    single["script"]["total_seconds"] = float(beat.get("seconds",1.0))
    single["storyboard"] = [p for p in project.get("storyboard",[]) if p.get("beat") == beat_id]
    single["shotlist"] = [s for s in project.get("shotlist",[]) if s.get("id") in (f"shot-sb-{beat_id}",f"shot-{beat_id}",beat_id)]
    single["prompt"] = f"{project.get('prompt','')} [render shot {beat_id}]"
    return reel.build_reel(
        single["prompt"], Path(out), profile=profile, blender=blender, device=device, ffmpeg_bin=ffmpeg,
        max_seconds=max_seconds, voiceover=voiceover, music=music, probe=probe, script=single["script"],
        shotlist=single["shotlist"], storyboard=single["storyboard"], style_pack=STYLE_PACKS.get(project.get("style_pack",""), project.get("style")),
        transcription_command=transcription_command)


def run_stage(project_path, stage: str, out=None, **kwargs) -> dict:
    project_path=Path(project_path);project=json.loads(project_path.read_text())
    style=project.get("style_pack","clean-explainer")
    if stage=="classification":
        provider=kwargs.get("provider") or provider_for_stage(project_path,"classification"); project["classification"]=classify_prompt(project["prompt"],provider=provider)
    elif stage=="research":
        provider=kwargs.get("provider") or provider_for_stage(project_path,"research")
        project["research"]=build_research(project["prompt"],project.get("classification",{"type":"hybrid"}),provider=provider,use_web=kwargs.get("research_web",False))
    elif stage=="script":
        provider=kwargs.get("provider") or provider_for_stage(project_path,"script")
        project["script"]=_script_with_provider(project["prompt"],provider=provider,max_seconds=kwargs.get("max_seconds",30.0))
    elif stage=="structure":
        project["structure"]=build_structure(project["prompt"],kwargs.get("max_seconds",30.0))
    elif stage=="storyboard":
        project["storyboard"]=build_storyboard(project.get("structure") or build_structure(project["prompt"],kwargs.get("max_seconds",30.0)))
    elif stage=="shotlist":
        project["shotlist"]=build_shotlist(project.get("storyboard") or [],reel.PROFILES[kwargs.get("profile","draft")]["fps"])
    elif stage=="audio":
        project["audio_plan"]=build_audio_plan(project.get("script") or reel.plan_script(project["prompt"]),style)
    elif stage=="mockups":
        dest=Path(out or project_path.parent/"mockups")
        mockups_config=load_provider_registry(project_path).get("mockups",{})
        provider=str(kwargs.get("provider_mockups") or kwargs.get("ai_provider") or mockups_config.get("provider","manual") or "manual").lower()
        ai_command=kwargs.get("ai_command") or kwargs.get("command") or mockups_config.get("command") or mockups_config.get("provider_args")
        if kwargs.get("ai_command") or provider=="command":
            if not ai_command:
                raise ValueError("AI-enhanced mockups require provider=command and a trusted command template")
            outputs=create_ai_mockups(project,dest,ai_command)
        elif provider in ("","manual","none"):
            outputs=create_mockups(project,dest)
        else:
            raise ValueError(
                f"AI-enhanced mockup provider {provider!r} is not wired; use provider=command with a trusted CLI adapter. "
                "Baseline SVG mockups remain available with provider=manual."
            )
        project["mockups"]=outputs
        result={"stage":stage,"outputs":outputs,"provider":provider,"ai_enhanced":bool(kwargs.get("ai_command") or provider=="command")}
        write_project(project,project_path);return result
    elif stage=="render":
        video_provider=kwargs.get("video_provider") or video_provider_for_stage(project_path,"video")
        result=build_from_project(
            project, Path(out or project_path.parent/"rendered"), profile=kwargs.get("profile","draft"),
            blender=kwargs.get("blender","blender"), device=kwargs.get("device","CPU"), ffmpeg=kwargs.get("ffmpeg","ffmpeg"),
            max_seconds=kwargs.get("max_seconds",30.0), voiceover=kwargs.get("voiceover"), music=kwargs.get("music"),
            music_gain=kwargs.get("music_gain",0.12), probe=kwargs.get("probe",True), video_provider=video_provider,
            transcription_command=kwargs.get("transcription_command"),
            voice_license=kwargs.get("voice_license","pending"), voice_consent=kwargs.get("voice_consent","pending"),
            music_license=kwargs.get("music_license","pending"), music_consent=kwargs.get("music_consent","pending"),
            ai_disclosure=kwargs.get("ai_disclosure"), disclosure_text=kwargs.get("disclosure_text",""),
            reviewer=kwargs.get("reviewer",""), approve_rights=kwargs.get("approve_rights",False),
            approve_voice_consent=kwargs.get("approve_voice_consent",False),
            approve_music=kwargs.get("approve_music",False), third_party=kwargs.get("third_party"))
        return {"stage":stage,"result":result}
    elif stage=="render-shot":
        shot=kwargs.get("shot") or kwargs.get("shot_id") or "p1"
        result=render_shot(
            project, shot, Path(out or project_path.parent/f"shot-{shot}"), profile=kwargs.get("profile","draft"),
            blender=kwargs.get("blender","blender"), device=kwargs.get("device","CPU"), ffmpeg=kwargs.get("ffmpeg","ffmpeg"),
            max_seconds=kwargs.get("max_seconds",30.0), voiceover=kwargs.get("voiceover"), music=kwargs.get("music"),
            probe=kwargs.get("probe",True), transcription_command=kwargs.get("transcription_command"))
        return {"stage":stage,"shot":shot,"result":result}
    elif stage=="critique":
        print(json.dumps(critique_project(project),indent=2));return critique_project(project)
    elif stage=="approve":
        approve_project(project,research=kwargs.get("research",False),rights=kwargs.get("rights",False),visual=kwargs.get("visual",False))
    elif stage=="export":
        dest=Path(out or project_path.parent/"export");return {"stage":stage,"output":str(export_project(project,dest))}
    elif stage=="import":
        return {"stage":stage,"project":import_project(Path(out or project_path))}
    else:
        raise ValueError("Unknown stage: "+stage)
    project["qa"].update(evaluate_gates(project));write_project(project,project_path);return {"stage":stage,"project":project_path}


def improve_project(project: dict, max_iterations: int = 3) -> dict:
    """Iteratively critique and revise the project until gates pass or budget exhausted."""
    history = []
    for i in range(max_iterations):
        critique = critique_project(project)
        history.append({"iteration": i + 1, "issues": critique["issues"]})
        if not critique["issues"]:
            break
        for issue in critique["issues"]:
            if "safe area" in issue:
                for beat in project["script"]["beats"]:
                    beat["on_screen"] = beat["on_screen"][:32]
            if "text" in issue:
                for beat in project["script"]["beats"]:
                    beat["on_screen"] = beat["on_screen"][:24]
            if "audio" in issue:
                pass
        project["qa"]["critique"] = critique
    project["qa"]["improve_history"] = history
    return project


def export_project(project: dict, dest: Path) -> Path:
    """Export a portable project bundle with manifest and checksums."""
    import hashlib
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": "1.0", "files": []}
    project_path = dest / "project.json"
    project_path.write_text(json.dumps(project, indent=2) + "\n")
    manifest["files"].append({"path": "project.json", "sha256": hashlib.sha256(project_path.read_bytes()).hexdigest()})
    for key in ("script", "storyboard", "shotlist", "audio_plan", "research", "rights"):
        if key in project:
            p = dest / f"{key}.json"
            p.write_text(json.dumps(project[key], indent=2) + "\n")
            manifest["files"].append({"path": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return dest


def import_project(bundle: Path) -> dict:
    """Import a portable project bundle and validate checksums."""
    import hashlib
    bundle = Path(bundle)
    manifest = json.loads((bundle / "manifest.json").read_text())
    for entry in manifest["files"]:
        p = bundle / entry["path"]
        if not p.is_file():
            raise ValueError("Missing file: " + entry["path"])
        if hashlib.sha256(p.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Checksum mismatch: " + entry["path"])
    return json.loads((bundle / "project.json").read_text())


def plan_project(prompt: str, max_seconds: float = 30.0, style: str = "clean-explainer", provider=None, research_web: bool = False) -> dict:
    if not prompt.strip():
        raise ValueError("prompt required")
    if style not in STYLE_PACKS:
        raise ValueError("unknown style pack: " + style)
    classification = classify_prompt(prompt, provider=provider)
    research = build_research(prompt, classification, provider=provider, use_web=research_web)
    script = _script_with_provider(prompt, provider=provider, max_seconds=max_seconds)
    structure = build_structure(prompt, max_seconds, script=script)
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
    project["context"] = default_context(project)
    project["context"]["style_pack"] = style
    project["qa"].update(evaluate_gates(project))
    return project


def write_project(project: dict, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(project, indent=2) + "\n")
    sync_context(path, project)
    return path


def build_from_project(project: dict, out: Path, profile: str = "draft", blender: str = "blender", device: str = "CPU", ffmpeg: str = "ffmpeg", max_seconds: float = 30.0, voiceover=None, music=None, tts_provider=None, tts_model=None, tts_base_url=None, tts_voice=None, tts_command=None, music_gain: float = 0.12, probe: bool = True, video_provider=None, transcription_command=None, voice_license="pending", voice_consent="pending", music_license="pending", music_consent="pending", ai_disclosure=None, disclosure_text="", reviewer="", approve_rights=False, approve_voice_consent=False, approve_music=False, third_party=None) -> dict:
    out = Path(out)
    audio_plan = project.get("audio_plan", {})
    if voiceover is None:
        voiceover = next((t.get("path") for t in audio_plan.get("tracks", []) if t.get("kind") == "voiceover" and t.get("path")), None)
    if music is None:
        music = next((t.get("path") for t in audio_plan.get("tracks", []) if t.get("kind") == "music" and t.get("path")), None)
    if video_provider:
        adapter = create_video_provider(video_provider)
        clip = adapter.generate_clip(
            project["prompt"], out / "video" / f"{adapter.name}.mp4",
            settings={"profile": profile, "max_seconds": max_seconds})
        project["external_video"] = clip
    result = reel.build_reel(
        project["prompt"], out, profile=profile, blender=blender, device=device,
        ffmpeg_bin=ffmpeg, max_seconds=max_seconds, probe=probe,
        voiceover=voiceover, music=music, tts_provider=tts_provider, tts_model=tts_model,
        tts_base_url=tts_base_url, tts_voice=tts_voice, tts_command=tts_command,
        music_gain=music_gain, script=project["script"],
        shotlist=project.get("shotlist"), storyboard=project.get("storyboard"),
        style_pack=STYLE_PACKS.get(project.get("style_pack",""), project.get("style")),
        transcription_command=transcription_command,
        voice_license=voice_license, voice_consent=voice_consent,
        music_license=music_license, music_consent=music_consent,
        ai_disclosure=ai_disclosure, disclosure_text=disclosure_text,
        reviewer=reviewer, approve_rights=approve_rights,
        approve_voice_consent=approve_voice_consent, approve_music=approve_music,
        third_party=third_party)
    project["qa"].update(result["qa"])
    release_file = out / "release.json"
    project["release"] = json.loads(release_file.read_text()) if release_file.is_file() else project.get("release")
    project["qa"]["critique"] = critique_project(project, result["qa"])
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
    plan.add_argument("--provider", choices=["command", "ollama", "openai-compatible", "chatgpt", "claude"])
    plan.add_argument("--model")
    plan.add_argument("--base-url")
    plan.add_argument("--provider-args", nargs=argparse.REMAINDER)
    plan.add_argument("--research", action="store_true", help="Fetch and verify web sources")
    build = sub.add_parser("build", help="Plan and render a draft preview")
    build.add_argument("--prompt", required=True)
    build.add_argument("--output", type=Path, required=True)
    build.add_argument("--profile", choices=sorted(reel.PROFILES), default="draft")
    build.add_argument("--max-seconds", type=float, default=30.0)
    build.add_argument("--style", choices=sorted(STYLE_PACKS), default="clean-explainer")
    build.add_argument("--blender", default="blender")
    build.add_argument("--device", default="CPU")
    build.add_argument("--ffmpeg", default="ffmpeg")
    build.add_argument("--provider", choices=["command", "ollama", "openai-compatible", "chatgpt", "claude"])
    build.add_argument("--model")
    build.add_argument("--base-url")
    build.add_argument("--provider-args", nargs=argparse.REMAINDER)
    build.add_argument("--research", action="store_true", help="Fetch and verify web sources")
    build.add_argument("--voiceover")
    build.add_argument("--music")
    build.add_argument("--music-gain", type=float, default=0.12)
    build.add_argument("--tts-provider")
    build.add_argument("--tts-model")
    build.add_argument("--tts-base-url")
    build.add_argument("--tts-voice")
    build.add_argument("--tts-command")
    build.add_argument("--transcription-command", help="Trusted transcription argv template; placeholders {input} {output}; checks lexical audio content sync")
    build.add_argument("--video-provider", choices=["manual", "flow", "google-flow", "runway", "runway-api", "google-veo"])
    build.add_argument("--no-probe", action="store_true")
    build.add_argument("--voice-license", default="pending")
    build.add_argument("--voice-consent", default="pending")
    build.add_argument("--music-license", default="pending")
    build.add_argument("--music-consent", default="pending")
    build.add_argument("--ai-disclosure", choices=["true", "false", "unset"], default="unset")
    build.add_argument("--disclosure-text", default="")
    build.add_argument("--reviewer", default="")
    build.add_argument("--approve-rights", action="store_true")
    build.add_argument("--approve-voice-consent", action="store_true")
    build.add_argument("--approve-music", action="store_true")
    build.add_argument("--third-party-json", type=Path)
    mockup = sub.add_parser("mockup", help="Create per-shot visual mockups")
    mockup.add_argument("--project", type=Path, required=True)
    mockup.add_argument("--output", type=Path)
    mockup.add_argument("--shot")
    mockup.add_argument("--ai-command", help="Trusted argv command template; placeholders {input} {output} {prompt}")
    render_shot_parser = sub.add_parser("render-shot", help="Render one shot to a fresh directory")
    render_shot_parser.add_argument("--project", type=Path, required=True)
    render_shot_parser.add_argument("--shot", required=True)
    render_shot_parser.add_argument("--output", type=Path)
    render_shot_parser.add_argument("--profile", choices=sorted(reel.PROFILES), default="draft")
    render_shot_parser.add_argument("--blender", default="blender")
    render_shot_parser.add_argument("--device", default="CPU")
    render_shot_parser.add_argument("--ffmpeg", default="ffmpeg")
    render_shot_parser.add_argument("--max-seconds", type=float, default=30.0)
    render_shot_parser.add_argument("--voiceover")
    render_shot_parser.add_argument("--music")
    render_shot_parser.add_argument("--transcription-command")
    render_shot_parser.add_argument("--no-probe", action="store_true")
    approve = sub.add_parser("approve", help="Approve research or rights in a project")
    approve.add_argument("--project", type=Path, required=True)
    approve.add_argument("--research", action="store_true")
    approve.add_argument("--rights", action="store_true")
    approve.add_argument("--visual", action="store_true")
    chat = sub.add_parser("chat", help="Propose project changes without applying them")
    chat.add_argument("--project", type=Path, required=True)
    chat.add_argument("--request", required=True)
    chat.add_argument("--provider", choices=["command", "ollama", "openai-compatible", "chatgpt", "claude"])
    chat.add_argument("--model")
    chat.add_argument("--base-url")
    chat.add_argument("--provider-args", nargs=argparse.REMAINDER)
    chat.add_argument("--proposal-out", type=Path)
    chat_apply = sub.add_parser("chat-apply", help="Apply an approved chat proposal")
    chat_apply.add_argument("--project", type=Path, required=True)
    chat_apply.add_argument("--proposal", type=Path, required=True)
    chat_apply.add_argument("--approve", action="store_true")
    context = sub.add_parser("context", help="Show persistent project context")
    context.add_argument("--project", type=Path, required=True)
    context_add = sub.add_parser("context-add", help="Record an approved or rejected decision")
    context_add.add_argument("--project", type=Path, required=True)
    context_add.add_argument("--note", required=True)
    context_add.add_argument("--reason", default="")
    context_add.add_argument("--rejected", action="store_true")
    providers = sub.add_parser("providers", help="Show or set provider registry")
    providers.add_argument("--project", type=Path, required=True)
    providers.add_argument("--set-stage")
    providers.add_argument("--provider")
    providers.add_argument("--model")
    providers.add_argument("--base-url")
    providers.add_argument("--voice")
    providers.add_argument("--command", help="Trusted argv command template for provider=command")
    providers.add_argument("--user", action="store_true")
    providers.add_argument("--test", action="store_true")
    stage = sub.add_parser("stage", help="Run any pipeline stage or stage range")
    stage.add_argument("--project", type=Path, required=True)
    stage.add_argument("--stage", choices=["classification","research","structure","script","storyboard","shotlist","audio","mockups","render","render-shot","critique","approve","export","import"])
    stage.add_argument("--from-stage", choices=["research","script","storyboard","shotlist","audio","mockups","render"])
    stage.add_argument("--to-stage", choices=["research","script","storyboard","shotlist","audio","mockups","render"])
    stage.add_argument("--output", type=Path)
    stage.add_argument("--shot")
    stage.add_argument("--profile", choices=sorted(reel.PROFILES), default="draft")
    stage.add_argument("--blender", default="blender")
    stage.add_argument("--device", default="CPU")
    stage.add_argument("--ffmpeg", default="ffmpeg")
    stage.add_argument("--max-seconds", type=float, default=30.0)
    stage.add_argument("--voiceover")
    stage.add_argument("--music")
    stage.add_argument("--music-gain", type=float, default=0.12)
    stage.add_argument("--transcription-command")
    stage.add_argument("--research", action="store_true")
    stage.add_argument("--rights", action="store_true")
    stage.add_argument("--visual", action="store_true")
    stage.add_argument("--ai-command", help="Trusted per-shot mockup CLI command; placeholders {input} {output} {prompt}")
    stage.add_argument("--no-probe", action="store_true")
    stage.add_argument("--voice-license", default="pending")
    stage.add_argument("--voice-consent", default="pending")
    stage.add_argument("--music-license", default="pending")
    stage.add_argument("--music-consent", default="pending")
    stage.add_argument("--ai-disclosure", choices=["true", "false", "unset"], default="unset")
    stage.add_argument("--disclosure-text", default="")
    stage.add_argument("--reviewer", default="")
    stage.add_argument("--approve-rights", action="store_true")
    stage.add_argument("--approve-voice-consent", action="store_true")
    stage.add_argument("--approve-music", action="store_true")
    stage.add_argument("--third-party-json", type=Path)
    critique = sub.add_parser("critique", help="Report gate and QA issues")
    critique.add_argument("--project", type=Path, required=True)
    improve_rendered = sub.add_parser("improve-rendered", help="Render bounded safe-area improvements to fresh outputs")
    improve_rendered.add_argument("--project", type=Path, required=True)
    improve_rendered.add_argument("--dest", type=Path, required=True)
    improve_rendered.add_argument("--max-iterations", type=int, default=3)
    improve_rendered.add_argument("--profile", choices=sorted(reel.PROFILES), default="draft")
    improve_rendered.add_argument("--blender", default="blender")
    improve_rendered.add_argument("--device", default="CPU")
    improve_rendered.add_argument("--ffmpeg", default="ffmpeg")
    improve_rendered.add_argument("--max-seconds", type=float, default=30.0)
    improve_rendered.add_argument("--voiceover")
    improve_rendered.add_argument("--music")
    improve_rendered.add_argument("--music-gain", type=float, default=0.12)
    improve_rendered.add_argument("--no-probe", action="store_true")
    improve = sub.add_parser("improve", help="Iteratively critique and revise")
    improve.add_argument("--project", type=Path, required=True)
    improve.add_argument("--max-iterations", type=int, default=3)
    export = sub.add_parser("export", help="Export portable project bundle")
    export.add_argument("--project", type=Path, required=True)
    export.add_argument("--dest", type=Path, required=True)
    package = sub.add_parser("package", help="Create portable Reeler package")
    package.add_argument("--project", type=Path, required=True)
    package.add_argument("--dest", type=Path, required=True)
    package.add_argument("--require-release", action="store_true", help="Refuse to package when the rights release gate fails")
    verify_package_parser = sub.add_parser("verify-package", help="Verify portable package checksums")
    verify_package_parser.add_argument("--bundle", type=Path, required=True)
    verify_package_parser.add_argument("--require-release", action="store_true", help="Fail when the rights release gate fails")
    imp = sub.add_parser("import", help="Import portable project bundle")
    imp.add_argument("--bundle", type=Path, required=True)
    creative = sub.add_parser("creative", help="Render an agent-authored full Blender scene without title-card constraints")
    creative.add_argument("response", type=Path, help="JSON with brief + production + assets")
    creative.add_argument("output", type=Path, help="Fresh output directory")
    creative.add_argument("--blender", default="blender")
    creative.add_argument("--device", choices=["CPU", "CUDA", "OPTIX"], default="CPU")
    creative.add_argument("--ffmpeg", default="ffmpeg")
    creative_prompt = sub.add_parser("creative-prompt", help="AI-invent + render an original supported Blender production from a plain-language prompt")
    creative_prompt.add_argument("--prompt", required=True)
    creative_prompt.add_argument("output", type=Path, help="Fresh output directory")
    creative_prompt.add_argument("--provider", choices=["command", "ollama", "openai-compatible", "chatgpt", "claude"], required=True)
    creative_prompt.add_argument("--model")
    creative_prompt.add_argument("--base-url")
    creative_prompt.add_argument("--provider-args", nargs=argparse.REMAINDER, help="Trusted command argv for provider=command")
    creative_prompt.add_argument("--blender", default="blender")
    creative_prompt.add_argument("--device", choices=["CPU", "CUDA", "OPTIX"], default="CPU")
    creative_prompt.add_argument("--ffmpeg", default="ffmpeg")
    assisted = sub.add_parser("assisted", help="Conversational external-AI production without Blender")
    assisted.add_argument("action", choices=["new","chat","prompt","shots","questions","answer","rights","next","advance","add-output","stage-output","import","schema","revise","approve","approve-output","approve-shot","assemble","package","verify","show","evaluate"])
    assisted.add_argument("session", type=Path, help="Session directory, session.json, or package bundle")
    assisted.add_argument("--prompt", default="")
    assisted.add_argument("--message", default="")
    assisted.add_argument("--app", choices=["chatgpt","google-flow","runway","google-veo","other"], default="chatgpt")
    assisted.add_argument("--mode", choices=["handoff","in_chat"], default="handoff")
    assisted.add_argument("--stage", default="")
    assisted.add_argument("stage_arg", nargs="?", default="", help="Stage for prompt/add-output/stage-output/import")
    assisted.add_argument("--shot", default="")
    assisted.add_argument("--question", default="")
    assisted.add_argument("--value", default="")
    assisted.add_argument("--output-id", default="")
    assisted.add_argument("--style", default="")
    assisted.add_argument("--duration", type=int, default=30)
    assisted.add_argument("--aspect", default="9:16")
    assisted.add_argument("--output-type", default="video")
    assisted.add_argument("--kind", default="text")
    assisted.add_argument("--content", default="")
    assisted.add_argument("--path", default="")
    assisted.add_argument("--source-url", default="")
    assisted.add_argument("--provider", default="")
    assisted.add_argument("--model", default="")
    assisted.add_argument("--base-url", default="")
    assisted.add_argument("--rights", default="pending")
    assisted.add_argument("--consent", default="pending")
    assisted.add_argument("--source", default="")
    assisted.add_argument("--notes", default="")
    assisted.add_argument("--audio-kind", default="")
    assisted.add_argument("--no-copy", action="store_true")
    assisted.add_argument("--json", default="", help="JSON payload for stage-output")
    assisted.add_argument("--dest", type=Path)
    assisted.add_argument("--require-release", action="store_true")
    assisted.add_argument("--reviewer", default="")
    assisted.add_argument("--note", default="")
    assisted.add_argument("--force", action="store_true")
    assisted.add_argument("--next", action="store_true")
    assisted.add_argument("--reject", action="store_true")
    assisted.add_argument("--research", action="store_true")
    assisted.add_argument("--factual", action="store_true")
    assisted.add_argument("--rights-approved", action="store_true")
    assisted.add_argument("--voice-consent", action="store_true")
    assisted.add_argument("--music", action="store_true")
    assisted.add_argument("--visual", action="store_true")
    assisted.add_argument("--audio", action="store_true")
    assisted.add_argument("--render", action="store_true")
    assisted.add_argument("--captions", action="store_true")
    assisted.add_argument("--release", action="store_true")
    args = parser.parse_args()
    provider = None
    if args.cmd in ("plan", "build", "chat") and args.provider == "command" and args.provider_args:
        provider = CommandProvider(args.provider_args)
    elif args.cmd in ("plan", "build", "chat") and args.provider and args.model:
        provider = create_provider(args.provider, args.model, args.base_url)
    if args.cmd == "plan":
        project = plan_project(args.prompt, args.max_seconds, args.style, provider, research_web=args.research)
        print(write_project(project, args.output))
    elif args.cmd == "mockup":
        output_dir=args.output or args.project.parent/"mockups"
        result=run_stage(args.project,"mockups",output_dir,ai_command=args.ai_command)
        outputs=result["outputs"]
        if args.shot:
            wanted=args.shot.removeprefix("beat_").removeprefix("sb-").removeprefix("shot-sb-").removeprefix("shot-")
            outputs=[o for o in outputs if o["beat"]==wanted or o["id"].endswith(wanted)]
        print(json.dumps(outputs,indent=2))
    elif args.cmd == "render-shot":
        print(json.dumps(render_shot(
            json.loads(args.project.read_text()), args.shot, args.output or args.project.parent/f"shot-{args.shot}",
            profile=args.profile, blender=args.blender, device=args.device, ffmpeg=args.ffmpeg,
            max_seconds=args.max_seconds, voiceover=args.voiceover, music=args.music, probe=not args.no_probe,
            transcription_command=args.transcription_command), indent=2))
    elif args.cmd == "approve":
        project = json.loads(args.project.read_text())
        approve_project(project, research=args.research, rights=args.rights, visual=args.visual)
        print(write_project(project, args.project))
        from .context import append_decision
        append_decision(args.project, "Approval flags", approved=True, reason="approve command")
    elif args.cmd == "chat":
        from .chat import propose_change
        result = propose_change(args.project, args.request, provider=provider)
        output = args.proposal_out or args.project.with_suffix(".proposal.json")
        output.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
    elif args.cmd == "chat-apply":
        from .chat import apply_chat_proposal
        print(json.dumps(apply_chat_proposal(args.project, args.proposal, approve=args.approve), indent=2))
    elif args.cmd == "context":
        from .context import context_packet
        print(json.dumps(context_packet(args.project), indent=2))
    elif args.cmd == "context-add":
        from .context import append_decision
        print(json.dumps(append_decision(args.project, args.note, approved=not args.rejected, reason=args.reason), indent=2))
    elif args.cmd == "providers":
        from .provider_registry import load_provider_registry, save_provider_registry, test_provider
        registry=load_provider_registry(args.project,user=args.user)
        if args.set_stage:
            stage_name=args.set_stage
            if stage_name not in registry: raise ValueError("Unknown provider stage")
            registry[stage_name].update({k:v for k,v in {"provider":args.provider,"model":args.model,"base_url":args.base_url,"voice":args.voice,"command":args.command}.items() if v is not None})
            print(save_provider_registry(args.project,registry,user=args.user))
        elif args.test:
            kind=args.provider or "manual"; model=args.model or args.command or ""; base_url=args.base_url or ""
            print(json.dumps(test_provider(kind,model,base_url),indent=2))
        else:
            print(json.dumps(registry,indent=2))
    elif args.cmd == "stage":
        kwargs={
            "provider":None,"max_seconds":args.max_seconds,"profile":args.profile,"blender":args.blender,
            "device":args.device,"ffmpeg":args.ffmpeg,"voiceover":args.voiceover,"music":args.music,
            "music_gain":args.music_gain,"probe":not args.no_probe,"research_web":args.research,
            "research":args.research,"rights":args.rights,"visual":args.visual,"shot":args.shot,
            "ai_command":args.ai_command,"transcription_command":args.transcription_command,
            "voice_license":args.voice_license,"voice_consent":args.voice_consent,
            "music_license":args.music_license,"music_consent":args.music_consent,
            "ai_disclosure":None if args.ai_disclosure=="unset" else args.ai_disclosure=="true",
            "disclosure_text":args.disclosure_text,"reviewer":args.reviewer,
            "approve_rights":args.approve_rights,"approve_voice_consent":args.approve_voice_consent,
            "approve_music":args.approve_music,
            "third_party":json.loads(args.third_party_json.read_text()) if args.third_party_json else [],
        }
        if args.from_stage or args.to_stage:
            order=["research","script","storyboard","shotlist","audio","mockups","render"]
            start=order.index(args.from_stage or order[0]);end=order.index(args.to_stage or order[-1])
            if end < start: raise ValueError("--to-stage must come after --from-stage")
            results=[]
            for name in order[start:end+1]:
                results.append(run_stage(args.project,name,args.output,**kwargs))
            print(json.dumps(results,indent=2))
        elif args.stage:
            print(json.dumps(run_stage(args.project,args.stage,args.output,**kwargs),indent=2))
        else:
            raise ValueError("Choose --stage or --from-stage/--to-stage")
    elif args.cmd == "critique":
        project = json.loads(args.project.read_text())
        print(json.dumps(critique_project(project), indent=2))
    elif args.cmd == "improve-rendered":
        print(json.dumps(improve_rendered_project(
            args.project, args.dest, args.max_iterations, args.profile, args.blender,
            args.device, args.ffmpeg, args.max_seconds, args.voiceover, args.music,
            None, None, None, None, None, args.music_gain, not args.no_probe), indent=2))
    elif args.cmd == "improve":
        project = json.loads(args.project.read_text())
        improve_project(project, args.max_iterations)
        print(write_project(project, args.project))
    elif args.cmd == "export":
        project = json.loads(args.project.read_text())
        print(export_project(project, args.dest))
    elif args.cmd == "package":
        from .package import package_project
        print(package_project(args.project,args.dest,require_release=args.require_release))
    elif args.cmd == "verify-package":
        from .package import verify_package
        print(json.dumps(verify_package(args.bundle,require_release=args.require_release),indent=2))
    elif args.cmd == "import":
        print(json.dumps(import_project(args.bundle), indent=2))
    elif args.cmd == "creative":
        from .creative import render_creative_response
        print(render_creative_response(args.response,args.output,blender=args.blender,device=args.device,ffmpeg=args.ffmpeg))
    elif args.cmd == "creative-prompt":
        from .creative import render_creative_prompt
        if args.provider == "command":
            if not args.provider_args: raise ValueError("provider=command requires trusted provider args after --provider-args")
            provider = CommandProvider(args.provider_args)
        else:
            if not args.model: raise ValueError("--model required")
            provider = create_provider(args.provider,args.model,args.base_url)
        print(render_creative_prompt(args.prompt,args.output,provider,blender=args.blender,device=args.device,ffmpeg=args.ffmpeg))
    elif args.cmd == "assisted":
        from .assisted import (
            add_output, advance_session, approve, approve_output, approve_shot, assemble_session,
            answer_question, evaluate, handle_message, import_stage_output, load_session,
            new_session, next_step, package_session, prompt_pack, questions, revise, set_rights,
            shot_prompts, verify_session_package,
        )
        from .assisted_contracts import stage_input_schema, stage_output_schema
        explicit_stage = bool(args.stage_arg or args.stage)
        stage = args.stage_arg or args.stage or "intent"
        if args.action == "schema":
            if not explicit_stage:raise ValueError("--stage required")
            if args.kind == "input":result=stage_input_schema(stage)
            elif args.kind == "data":result=stage_output_schema(stage)["properties"]["data"]
            else:result=stage_output_schema(stage)
        elif args.action == "new":
            if not args.prompt.strip():raise ValueError("--prompt required")
            result={"session":str(new_session(args.prompt,args.session,args.app,args.style,args.duration,args.aspect,args.output_type))}
        elif args.action == "chat":
            provider=None
            if args.provider:
                if not args.model:raise ValueError("--model required when --provider is set")
                provider=create_provider(args.provider,args.model,args.base_url or None)
            message=args.message or args.prompt
            result=handle_message(args.session,message,provider=provider,stage=stage,app=args.app,mode=args.mode);result.pop("session",None)
        elif args.action == "prompt":
            result=prompt_pack(load_session(args.session),stage,args.shot,args.app,args.mode)
        elif args.action == "shots":
            result=shot_prompts(load_session(args.session),args.app)
        elif args.action == "questions":
            result=questions(load_session(args.session),stage if explicit_stage else None)
        elif args.action == "answer":
            if not args.question:raise ValueError("--question required")
            result=answer_question(args.session,args.question,args.value)
        elif args.action == "rights":
            result=set_rights(args.session,**(json.loads(args.json) if args.json.strip() else {}))
        elif args.action == "next":
            result=next_step(args.session)
        elif args.action == "advance":
            result=advance_session(args.session,args.force)
        elif args.action == "add-output":
            result=add_output(args.session,stage,args.kind,args.content,args.path,args.source_url,args.shot,args.provider or args.app,args.model,args.rights,args.consent,args.source,args.notes,args.audio_kind,not args.no_copy)
        elif args.action in ("stage-output","import"):
            payload=json.loads(args.json) if args.json.strip() else None
            result=import_stage_output(args.session,stage,args.content,payload,path=args.path,shot=args.shot,provider=args.provider or args.app,model=args.model,rights=args.rights,consent=args.consent,source=args.source,notes=args.notes,audio_kind=args.audio_kind)
            result.pop("session",None)
        elif args.action == "revise":
            result=revise(args.session,args.message or args.prompt,stage,args.shot,args.mode)
        elif args.action == "approve":
            result=approve(args.session,research=args.research,factual=args.factual,rights=args.rights_approved,voice_consent=args.voice_consent,visual=args.visual,audio=args.audio,render=args.render,captions=args.captions,release=args.release,shot=args.shot,reviewer=args.reviewer,note=args.note,music=args.music)
        elif args.action == "approve-output":
            output_id = args.output_id or args.stage_arg
            if not output_id:raise ValueError("--output-id required")
            result=approve_output(args.session,output_id,not args.reject,args.note,args.reviewer)
            result["evaluation"].pop("session",None)
        elif args.action == "approve-shot":
            shot = args.shot or args.stage_arg
            if not shot:raise ValueError("--shot required")
            result=approve_shot(args.session,shot,args.note,args.reviewer)
            result["evaluation"].pop("session",None)
        elif args.action == "assemble":
            result=assemble_session(args.session);result["evaluation"].pop("session",None)
        elif args.action == "package":
            dest = args.dest or (Path(args.stage_arg) if args.stage_arg else None)
            if dest is None:raise ValueError("--dest required")
            result=package_session(args.session,dest,args.require_release)
        elif args.action == "verify":
            result=verify_session_package(args.session,args.require_release)
        elif args.action == "show":
            result=next_step(args.session) if args.next else load_session(args.session)
        elif args.action == "evaluate":
            result=evaluate(args.session);result.pop("session",None)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    elif args.cmd == "build":
        project = plan_project(args.prompt, args.max_seconds, args.style, provider, research_web=args.research)
        third_party = json.loads(args.third_party_json.read_text()) if args.third_party_json else []
        result = build_from_project(project, args.output, args.profile, args.blender, args.device, args.ffmpeg, args.max_seconds, args.voiceover, args.music, args.tts_provider, args.tts_model, args.tts_base_url, args.tts_voice, args.tts_command, args.music_gain, not args.no_probe, video_provider=args.video_provider, transcription_command=args.transcription_command, voice_license=args.voice_license, voice_consent=args.voice_consent, music_license=args.music_license, music_consent=args.music_consent, ai_disclosure=None if args.ai_disclosure == "unset" else args.ai_disclosure == "true", disclosure_text=args.disclosure_text, reviewer=args.reviewer, approve_rights=args.approve_rights, approve_voice_consent=args.approve_voice_consent, approve_music=args.approve_music, third_party=third_party)
        print(json.dumps(result["qa"], indent=2))


if __name__ == "__main__":
    main()