"""Conversational assisted production through external AI apps; no Blender required.

This is an explicitly selected output mode, separate from Reeler Blender rendering.
Prompts and artifacts are handed to external apps manually unless a separately
configured provider adapter is supplied. Nothing is auto-driven or silently
substituted for Blender output.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shlex
import shutil
import subprocess
import time
import uuid
from pathlib import Path

from . import package as package_mod
from . import release as release_mod
from .assisted_contracts import (
    CONTRACT_VERSION,
    INPUT_CONTRACT,
    OUTPUT_CONTRACT,
    OUTPUT_STATUSES,
    ContractError,
    parse_contract_json,
    stage_input_schema,
    stage_output_schema,
    validate_stage_input,
    validate_stage_output,
)

SECRET_PATTERNS = [
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]+", re.I),
    re.compile(r"\b(api[_-]?key|api[_-]?secret|token|password|authorization)\s*[:=]\s*\S+", re.I),
    re.compile(r"\b(?:sk|rw)_[A-Za-z0-9_-]{12,}\b|\bsk-[A-Za-z0-9_-]{12,}\b|\bAIza[A-Za-z0-9_-]{20,}\b"),
]
SECRET_KEY_RE = re.compile(r"key|secret|token|password|authorization|credential", re.I)

STAGES = [
    {"id": "intent", "title": "Goal + constraints", "purpose": "Clarify audience, goal, format, length, style, factual status, rights, disclosure, available references, and hard constraints.", "output": "Confirmed creative + production brief", "app": "chatgpt"},
    {"id": "research", "title": "Research + fact check", "purpose": "Find verified sources, check claims/recency/contradictions, identify what must remain fiction, collect reference material, and flag rights/consent.", "output": "Sourced research notes + claim checks + rights notes + open questions", "app": "chatgpt"},
    {"id": "structure", "title": "Concept + structure", "purpose": "Invent an original structure appropriate to the goal; define hook, beats, escalation, payoff, CTA, pacing, and required scenes; no copied creator identity or protected work.", "output": "Concept + section/scene outline + emotional arc + production notes", "app": "chatgpt"},
    {"id": "script", "title": "Script + narration", "purpose": "Write shot-specific narration/dialogue/on-screen copy; preserve factual source boundaries; match timing; proofread; mark claims requiring verification.", "output": "Timed script + voiceover/dialogue + on-screen copy + fact/rights notes", "app": "chatgpt"},
    {"id": "storyboard", "title": "Storyboard + references", "purpose": "Describe each shot’s composition, subject, environment, camera, motion, lighting, style, continuity, transitions, and visual references; create per-shot reference-image prompts when useful.", "output": "Shot storyboard + per-shot reference prompts + continuity notes", "app": "chatgpt"},
    {"id": "shotlist", "title": "Shotlist + production sheets", "purpose": "Create stable shot IDs, shot number, duration, aspect ratio, camera, framing, motion, assets, audio, dialogue, negative constraints, output requirements, and per-shot generation prompts.", "output": "Complete per-shot production sheets + image/video/audio prompts", "app": "chatgpt"},
    {"id": "audio", "title": "Audio + voiceover + music + SFX", "purpose": "Plan narration/dialogue, timing, voice choice, voice consent, pronunciation, music licensing, SFX, ambience, sync, loudness, captions; create separate audio-generation prompts when needed.", "output": "Audio cue sheet + per-clip prompts + voice/music/SFX provenance + consent", "app": "chatgpt"},
    {"id": "mockups", "title": "Mockups + references", "purpose": "Create per-shot low-cost visual mockups/reference frames; verify composition/readability; revise prompts; keep generated references separate from final output.", "output": "Per-shot mockups + observations + revised prompts + source/rights", "app": "google-flow"},
    {"id": "production", "title": "Generate per-shot video + assets", "purpose": "Generate each shot in external apps; track shot ID, app/model, exact prompt, reference inputs, settings, output file/URL, generated audio, source, license, disclosure, attempts, observations.", "output": "Generated shots/assets + provenance + notes + revision requests", "app": "google-flow"},
    {"id": "render", "title": "Collect outputs + assemble", "purpose": "Verify files/URLs, shot duration/aspect/frame/audio, trim, order, transitions, captions, audio sync, color, output format; record assembly choices; use external app/editor; no claim Blender rendered.", "output": "Assembled output + per-shot sources + captions + audio + QA notes", "app": "google-flow"},
    {"id": "review", "title": "Review + QA", "purpose": "Inspect actual output at full speed + slow motion + per shot; check prompt match, facts, safe area, readability, composition, continuity, animation, temporal artifacts, audio, captions, rights, disclosure; record measured + human observations.", "output": "Review evidence + issues + approvals + remaining risks", "app": "chatgpt"},
    {"id": "revision", "title": "Targeted revision", "purpose": "Revise only named shots/issues; preserve accepted shots; record before/after + prompts/settings changes; render fresh outputs; preserve baseline; re-check identical shot IDs.", "output": "Targeted revision pack + before/after evidence + unchanged shots", "app": "google-flow"},
    {"id": "final", "title": "Final package", "purpose": "Collect final output + source project + shot prompts + generated assets + captions/audio + provenance + licenses/consent + revision history + QA + reproducible instructions; human approval separate.", "output": "Final delivery package + provenance + approvals + limitations", "app": "chatgpt"},
]

APP_PROFILES = {
    "chatgpt": {
        "name": "ChatGPT",
        "setup": "Open ChatGPT. Attach relevant source files/images. Choose a model appropriate for the task; do not paste secrets. Paste the prompt. Ask for uncertainty + source checks, not invented citations.",
        "handoff": "Copy prompt → ChatGPT → return text/images/transcript + source/provenance here.",
    },
    "google-flow": {
        "name": "Google Flow",
        "setup": "Open Google Flow manually. Create/select a fresh project. Upload only licensed references. Paste shot prompt. Choose supported model/settings, aspect ratio, duration, references, audio, style. Check current provider rules + rights.",
        "handoff": "Copy shot prompt → Google Flow → generate → download output → return file/URL + prompt/settings/provenance here.",
        "note": "Manual handoff; no verified official Google Flow API; no auto-driving; no claim generated video is Blender output.",
    },
    "runway": {
        "name": "Runway",
        "setup": "Open Runway manually. Choose a currently supported model. Supply licensed start/end/reference images when required. Set prompt, aspect ratio, duration, motion, seed, audio, camera where supported. Check provider account + rights.",
        "handoff": "Copy shot prompt → Runway → generate → download output → return provenance here.",
        "note": "Manual mode; separate optional Reeler Runway API mode requires key + supported model + permission.",
    },
    "google-veo": {
        "name": "Google Veo",
        "setup": "Use Google Veo in an app/platform where available, or choose Reeler `google-veo` separately when configured. Verify currently supported model/version, duration/resolution, references, aspect ratio, audio, safety, account/project permission, rights.",
        "handoff": "Copy shot prompt → Google Veo → generate → return output + provenance here.",
        "note": "Official Veo API support varies by Google product/project/model; Google Flow is separate. No unverified Flow API.",
    },
    "other": {
        "name": "External AI app",
        "setup": "Use any external app. Record app + model + version, exact prompt, inputs, settings, output, source, license, consent, disclosure, safety notes. Check provider capabilities + rights.",
        "handoff": "Copy prompt → external app → return output + provenance here.",
    },
}

GUARDRAILS = [
    "Invent original content; don’t imitate a living artist/creator, private person, likeness, voice, trademark, protected work, or real product without permission.",
    "Factual claims require verified sources; uncertainty + contradictions + recency stay visible; fiction is explicitly invented.",
    "No secrets/API keys in prompts, sessions, outputs, provenance, or repo.",
    "No generated-video substitution for Reeler Blender output in Blender mode. This separate mode explicitly outputs external-AI artifacts only.",
    "Third-party assets, music, voice, image, video, generated output require license + attribution + consent where applicable + disclosure.",
    "Rendered/numeric checks don’t equal factual, rights, audio, visual, or production acceptance. Human approval separate.",
    "Unsupported app capabilities are reported; prompts don’t invent app features or silently downgrade.",
]

SCHEMA_VERSION = 3
ASPECTS = ("9:16", "16:9", "1:1", "4:5", "3:4", "auto")
OUTPUT_TYPES = ("video", "image", "audio", "mixed", "text")
STAGE_ORDER = [stage["id"] for stage in STAGES]
MEDIA_KINDS = ("video", "image", "audio", "file")

# Standard interview questions. The first stage must be completed before the
# production stages are treated as ready. Other stages add useful constraints
# without forcing a long questionnaire on a small job.
QUESTION_BANK = {
    "intent": [
        {"id": "platform", "field": "platform", "question": "Where will this be published?", "type": "text", "required": True, "example": "TikTok / Instagram Reels / YouTube Shorts / internal review", "suggestions": ["TikTok / Reels / Shorts", "YouTube", "Internal review", "Website embed"]},
        {"id": "audience", "field": "audience", "question": "Who is the audience, and what do they already know?", "type": "text", "required": True, "example": "New gardeners; no jargon"},
        {"id": "goal", "field": "goal", "question": "What should the viewer do or feel after watching?", "type": "text", "required": True, "example": "Understand one watering mistake and save the reel"},
        {"id": "format", "field": "format", "question": "What format and output type do you need?", "type": "choice", "required": True, "options": list(OUTPUT_TYPES), "example": "video"},
        {"id": "duration_seconds", "field": "duration_seconds", "question": "How long should the finished piece be, in seconds?", "type": "number", "required": True, "example": "30"},
        {"id": "aspect_ratio", "field": "aspect_ratio", "question": "What aspect ratio should it use?", "type": "choice", "required": True, "options": list(ASPECTS), "example": "9:16"},
        {"id": "tone", "field": "tone", "question": "What tone and visual style should it have?", "type": "text", "required": True, "example": "Warm, practical, cinematic but not glossy", "suggestions": ["Warm and practical", "Upbeat and clean", "Cinematic and moody", "Playful and bright", "Calm and minimal"]},
        {"id": "factual_status", "field": "factual_status", "question": "Is this fiction, factual, or mixed? If factual, what must be verified?", "type": "choice", "required": True, "options": ["fiction", "factual", "mixed"], "example": "factual"},
        {"id": "references", "field": "references", "question": "What references, source material, or input images should be used?", "type": "text", "required": False, "example": "Two licensed photos; no third-party footage", "suggestions": ["No third-party footage", "Use only original or licensed visuals", "I will provide product photos", "Use the attached storyboard images"]},
        {"id": "constraints", "field": "constraints", "question": "What must not change, and what constraints should every stage respect?", "type": "text", "required": False, "example": "No human faces; keep the product label readable", "suggestions": ["No human faces", "Keep product label readable", "No on-screen text", "Vertical-safe framing", "No fake claims"]},
        {"id": "disclosure_required", "field": "disclosure_required", "question": "Is AI-generated or AI-assisted disclosure required?", "type": "boolean", "required": True, "example": "true"},
        {"id": "disclosure_text", "field": "disclosure_text", "question": "If disclosure is required, what exact text should be shown?", "type": "text", "required": False, "example": "Created with AI assistance"},
    ],
    "research": [
        {"id": "research_claims", "field": "research_claims", "question": "Which claims or uncertainties need sources before scripting?", "type": "text", "required": False, "example": "Watering frequency; plant toxicity"},
        {"id": "research_boundaries", "field": "research_boundaries", "question": "What must remain fiction or be excluded even if it is plausible?", "type": "text", "required": False},
    ],
    "structure": [
        {"id": "hook", "field": "hook", "question": "What hook should earn the first two seconds?", "type": "text", "required": False},
        {"id": "structure_notes", "field": "structure_notes", "question": "What beats, escalation, payoff, and CTA should the structure use?", "type": "text", "required": False},
    ],
    "script": [
        {"id": "narration_required", "field": "narration_required", "question": "Is narration, dialogue, or on-screen copy required?", "type": "boolean", "required": False},
        {"id": "script_notes", "field": "script_notes", "question": "What must the script preserve or avoid?", "type": "text", "required": False},
    ],
    "storyboard": [
        {"id": "visual_style", "field": "visual_style", "question": "What visual style, palette, and continuity rules should the storyboard follow?", "type": "text", "required": False},
        {"id": "continuity", "field": "continuity", "question": "What characters, locations, props, or screen direction must stay consistent?", "type": "text", "required": False},
        {"id": "reference_images", "field": "reference_images", "question": "Which licensed reference images or storyboard inputs should be attached per shot?", "type": "text", "required": False},
    ],
    "shotlist": [
        {"id": "shot_count_target", "field": "shot_count_target", "question": "How many shots do you want, or what pacing target should the shotlist hit?", "type": "text", "required": False, "example": "6 shots, 3-5 seconds each", "suggestions": ["6 shots, 3-5 seconds each", "10 shots, 2-3 seconds each", "4 shots, 5-8 seconds each"]},
        {"id": "shotlist_notes", "field": "shotlist_notes", "question": "What must every shot prompt include for consistency and safety?", "type": "text", "required": False},
    ],
    "audio": [
        {"id": "voice_required", "field": "voice_required", "question": "Is voiceover or dialogue required? Who owns/consents to the voice?", "type": "text", "required": False, "suggestions": ["No voiceover", "Original voiceover with consent", "TTS voice under provider terms"]},
        {"id": "music_required", "field": "music_required", "question": "Is music or SFX required, and what license/consent applies?", "type": "text", "required": False, "suggestions": ["No music", "Original music", "Licensed track", "Generated music under provider terms"]},
    ],
    "production": [
        {"id": "generation_notes", "field": "generation_notes", "question": "What settings, references, or per-shot constraints must the external app receive?", "type": "text", "required": False, "suggestions": ["Keep the same character and product across shots", "Use only the provided reference images", "No logos or text in generated frames"]},
    ],
    "review": [
        {"id": "review_method", "field": "review_method", "question": "How will the actual output be reviewed (full speed, slow motion, per shot, audio)?", "type": "text", "required": False, "suggestions": ["Full speed, then slow motion, then per shot", "Check audio sync and captions separately", "Compare against the approved baseline"]},
        {"id": "remaining_risks", "field": "remaining_risks", "question": "What risks or unverified claims must remain visible in the review?", "type": "text", "required": False, "suggestions": ["Unverified factual claims", "Rights or consent not confirmed", "Audio sync not checked", "Visual quality not reviewed"]},
    ],
    "final": [
        {"id": "delivery_format", "field": "delivery_format", "question": "What final files, captions, audio, and editable sources must the package contain?", "type": "text", "required": False, "suggestions": ["MP4 + separate audio", "MP4 + captions + editable source", "Vertical + square versions", "Review package only"]},
    ],
}

def _brief_defaults(prompt: str, style: str, duration: int, aspect: str, output_type: str) -> dict:
    return {
        "platform": "",
        "audience": "",
        "goal": prompt.strip(),
        "format": output_type,
        "duration_seconds": duration,
        "aspect_ratio": aspect,
        "tone": style,
        "factual_status": "",
        "references": "",
        "constraints": "",
        "disclosure_required": None,
        "disclosure_text": "",
        "research_claims": "",
        "research_boundaries": "",
        "hook": "",
        "structure_notes": "",
        "narration_required": None,
        "script_notes": "",
        "visual_style": "",
        "continuity": "",
        "reference_images": "",
        "shot_count_target": "",
        "shotlist_notes": "",
        "voice_required": "",
        "music_required": "",
        "generation_notes": "",
        "review_method": "",
        "remaining_risks": "",
        "delivery_format": "",
    }


def _upgrade_session(session: dict) -> dict:
    """Add current-schema fields in memory. Older sessions remain readable."""
    if not isinstance(session, dict):
        raise ValueError("Assisted session must be an object")
    session.setdefault("brief", _brief_defaults(
        str(session.get("prompt") or session.get("goal") or ""),
        str(session.get("style") or ""),
        int(session.get("duration_seconds") or 30),
        str(session.get("aspect_ratio") or "9:16"),
        str(session.get("output_type") or "video"),
    ))
    session.setdefault("answers", {})
    session.setdefault("shot_approvals", {})
    session.setdefault("reviewer", "")
    session.setdefault("reviewed_at", None)
    rights = session.setdefault("rights", {})
    rights.setdefault("third_party", [])
    rights.setdefault("attribution", [])
    rights.setdefault("voice_consent", "pending")
    rights.setdefault("music_license", "pending")
    rights.setdefault("image_video_rights", "pending")
    rights.setdefault("ai_disclosure", None)
    rights.setdefault("disclosure_text", "")
    rights.setdefault("disclosure", "AI-assisted/generated content disclosure status pending")
    session["schema_version"] = max(int(session.get("schema_version") or 1), SCHEMA_VERSION)
    session.setdefault("contracts", {"input": INPUT_CONTRACT, "output": OUTPUT_CONTRACT, "version": CONTRACT_VERSION})
    for output in session.get("outputs", []):
        if not output.get("contract_status"):
            output["contract_status"] = "valid" if output.get("contract") == OUTPUT_CONTRACT else "legacy"
    for stage in session.get("stages", []):
        stage.setdefault("status", "not_started")
        stage.setdefault("outputs", [])
        stage.setdefault("notes", "")
    return session


def _now(): return time.time()
def _secret_safe_text(value: str) -> str:
    text = str(value)
    for pattern in SECRET_PATTERNS:
        if pattern.search(text): raise ValueError("Secrets are not allowed in assisted-session content")
    return text


def _clean(value, key=""):
    if key and SECRET_KEY_RE.search(key): raise ValueError("Secret-like key not allowed: " + key)
    if isinstance(value, dict): return {str(k): _clean(v,str(k)) for k,v in value.items()}
    if isinstance(value, list): return [_clean(v) for v in value]
    if isinstance(value, str): return _secret_safe_text(value)
    return value


def _write_atomic(path: Path, data: dict):
    path = Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    temporary.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    temporary.replace(path)


def _read(path: Path) -> dict:
    data=json.loads(Path(path).read_text())
    if not isinstance(data,dict):raise ValueError("Assisted session must be object")
    return data


def session_root(session_path: Path) -> Path:
    session_path=Path(session_path)
    return session_path.parent if session_path.suffix else session_path


def session_file(session_path: Path) -> Path:
    session_path=Path(session_path)
    return session_path if session_path.suffix==".json" else session_path/"session.json"


def load_session(session_path: Path) -> dict:
    return _upgrade_session(_read(session_file(session_path)))


def save_session(session_path: Path, session: dict):
    _write_atomic(session_file(session_path), _clean(_upgrade_session(session)))


def new_session(
    prompt: str,
    session_path: Path,
    app: str = "chatgpt",
    style: str = "",
    duration_seconds: int = 30,
    aspect_ratio: str = "9:16",
    output_type: str = "video",
    session_id: str = "",
) -> Path:
    if not isinstance(prompt,str) or not prompt.strip():raise ValueError("prompt required")
    _secret_safe_text(prompt);_secret_safe_text(style)
    if app not in APP_PROFILES:raise ValueError("Unsupported external AI app: " + app)
    if output_type not in OUTPUT_TYPES:raise ValueError("Unsupported output type")
    if aspect_ratio not in ASPECTS:raise ValueError("Unsupported aspect ratio")
    if duration_seconds < 1 or duration_seconds > 3600:raise ValueError("duration_seconds out of range")
    session_path=Path(session_path);target=session_file(session_path)
    if target.exists():raise FileExistsError(f"Output exists: {target}")
    session = {
        "schema_version":SCHEMA_VERSION,
        "contracts":{"input":INPUT_CONTRACT,"output":OUTPUT_CONTRACT,"version":CONTRACT_VERSION},
        "id":session_id or uuid.uuid4().hex,
        "created":_now(),
        "updated":_now(),
        "mode":"assisted-ai",
        "renderer":"external-ai",
        "blender_used":False,
        "app":app,
        "app_profile":APP_PROFILES[app],
        "prompt":prompt.strip(),
        "goal":prompt.strip(),
        "style":style,
        "duration_seconds":duration_seconds,
        "aspect_ratio":aspect_ratio,
        "output_type":output_type,
        "brief":_brief_defaults(prompt,style,duration_seconds,aspect_ratio,output_type),
        "answers":{},
        "shot_approvals":{},
        "reviewer":"",
        "reviewed_at":None,
        "current_stage":"intent",
        "stages":[{**stage,"status":"not_started","outputs":[],"notes":""} for stage in STAGES],
        "shots":[],
        "conversation":[],
        "outputs":[],
        "artifacts":[],
        "research":{"status":"not_checked","claims":[],"sources":[],"factcheck_notes":[]},
        "rights":{"status":"pending","third_party":[],"voice_consent":"pending","music_license":"pending","image_video_rights":"pending","attribution":[],"disclosure":"AI-assisted/generated content disclosure status pending","ai_disclosure":None,"disclosure_text":""},
        "approvals":{"research":False,"factual":False,"rights":False,"voice_consent":False,"visual":False,"audio":False,"render":False,"captions":False,"release":False},
        "revision_requests":[],
        "history":[{"created":_now(),"kind":"session_created","message":"Assisted external-AI session created"}],
        "provenance":[],
        "notes":[],
    }
    session["conversation"].append({"role":"assistant","created":_now(),"content":"What would you like to create? I’ll ask a short standard interview, then guide each production stage. Start with the goal, audience, platform, length, format, tone, factual vs fiction, references, rights/consent, disclosure, and anything that must not change."})
    _write_atomic(target,_clean(session))
    return target


def _stage(session: dict,stage_id: str) -> dict:
    for stage in session["stages"]:
        if stage["id"]==stage_id:return stage
    raise ValueError("Unknown stage: " + stage_id)


def _stage_index(stage_id: str) -> int:
    try:
        return STAGE_ORDER.index(stage_id)
    except ValueError:
        raise ValueError("Unknown stage: " + stage_id) from None


def _brief_value(session: dict, question: dict):
    field_name = question.get("field") or question["id"]
    if field_name == "disclosure_required":
        return (session.get("rights") or {}).get("ai_disclosure")
    if field_name == "disclosure_text":
        return (session.get("rights") or {}).get("disclosure_text")
    if field_name in ("duration_seconds", "aspect_ratio"):
        return session.get(field_name)
    return (session.get("brief") or {}).get(field_name)


def questions(session: dict, stage_id: str | None = None) -> dict:
    """Return the standard interview questions and their current answers."""
    stage_id = stage_id or session.get("current_stage", "intent")
    _stage(session, stage_id)
    answers = session.get("answers") or {}
    result = []
    for question in QUESTION_BANK.get(stage_id, []):
        record = answers.get(question["id"])
        value = record.get("value") if isinstance(record, dict) else record
        if value in (None, ""):
            value = _brief_value(session, question)
        answered = value not in (None, "", [])
        result.append({
            **question,
            "answer": value,
            "status": "answered" if answered else ("missing" if question.get("required") else "optional"),
        })
    missing = [item for item in result if item["status"] == "missing"]
    return {
        "stage": stage_id,
        "questions": result,
        "missing_required": missing,
        "complete": not missing,
        "next_question": missing[0] if missing else None,
    }


def answer_question(session_path: Path, question_id: str, value) -> dict:
    """Record one interview answer and update the structured brief."""
    session_path = session_file(session_path)
    session = _read(session_path)
    _upgrade_session(session)
    question = next((q for q in QUESTION_BANK.get(session.get("current_stage", "intent"), []) if q["id"] == question_id), None)
    if question is None:
        question = next((q for stage in QUESTION_BANK.values() for q in stage if q["id"] == question_id), None)
    if question is None:
        raise ValueError("Unknown question: " + question_id)
    kind = question.get("type", "text")
    if kind == "boolean":
        if isinstance(value, str):
            low = value.strip().lower()
            if low in ("true", "yes", "1", "on"):
                value = True
            elif low in ("false", "no", "0", "off"):
                value = False
            else:
                raise ValueError("Answer must be true or false")
        if not isinstance(value, bool):
            raise ValueError("Answer must be true or false")
    elif kind == "number":
        if isinstance(value, bool):
            raise ValueError("Answer must be a number")
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ValueError("Answer must be a number") from None
        if question["id"] == "duration_seconds" and not 1 <= value <= 3600:
            raise ValueError("duration_seconds out of range")
    elif kind == "choice":
        if value not in question.get("options", []):
            raise ValueError("Answer must be one of: " + ", ".join(question.get("options", [])))
    else:
        value = str(value or "").strip()
        if len(value) > 5000:
            raise ValueError("Answer is too long")
        _secret_safe_text(value)
    if question.get("required") and value in (None, "", []):
        raise ValueError("A required answer cannot be empty")
    session.setdefault("answers", {})[question_id] = {"value": value, "stage": session.get("current_stage", "intent"), "answered": _now()}
    field_name = question.get("field") or question_id
    brief = session.setdefault("brief", {})
    if field_name == "disclosure_required":
        session.setdefault("rights", {})["ai_disclosure"] = value
    elif field_name == "disclosure_text":
        session.setdefault("rights", {})["disclosure_text"] = value
        brief["disclosure_text"] = value
    elif field_name in ("duration_seconds", "aspect_ratio"):
        session[field_name] = value
        brief[field_name] = value
    else:
        brief[field_name] = value
        if field_name == "goal":
            session["goal"] = value
        elif field_name == "tone":
            session["style"] = value
        elif field_name == "format":
            session["output_type"] = value
    session["updated"] = _now()
    session.setdefault("history", []).append({"created": _now(), "kind": "answer", "question_id": question_id, "stage": session.get("current_stage")})
    _write_atomic(session_path, _clean(session))
    return {"question_id": question_id, "question": question, "brief": session["brief"], "questions": questions(session), "next": next_step(session_path)}


def _next_guided_stage(session: dict, stage_id: str) -> str | None:
    index = _stage_index(stage_id)
    for candidate in STAGE_ORDER[index + 1:]:
        if candidate == "revision" and not session.get("revision_requests"):
            continue
        return candidate
    return None


def next_step(session_path: Path) -> dict:
    """Return the next guided action without mutating the session."""
    session_path = session_file(session_path)
    session = load_session(session_path)
    stage_id = session.get("current_stage", "intent")
    if stage_id not in STAGE_ORDER:
        stage_id = "intent"
    q = questions(session, stage_id)
    if not q["complete"]:
        return {
            "action": "answer_questions",
            "stage": stage_id,
            "questions": q,
            "message": "Answer the remaining required interview questions before producing this stage.",
        }
    outputs = [output for output in session.get("outputs", []) if output.get("stage") == stage_id]
    if stage_id == "intent":
        next_stage = _next_guided_stage(session, stage_id)
        return {"action": "advance", "stage": stage_id, "next_stage": next_stage, "message": "Brief complete. Move to the next production stage."}
    if stage_id == "final":
        return {"action": "package", "stage": stage_id, "message": "Final package is ready to create; human release approval remains separate."}
    if not outputs:
        pack = prompt_pack(session, stage_id, app=session.get("app"))
        return {
            "action": "produce_stage_output",
            "stage": stage_id,
            "prompt": pack["prompt"],
            "output_contract": pack["output_contract"],
            "schema": pack.get("response_schema"),
            "message": "Copy this stage's JSON input contract, then import one reeler.assisted.stage-output envelope in step 5. Attach files or URLs separately.",
        }
    accepted = [output for output in outputs if output.get("approved")]
    if not accepted:
        return {
            "action": "review_or_accept",
            "stage": stage_id,
            "outputs": [{"id": o.get("id"), "shot": o.get("shot"), "kind": o.get("kind"), "stage": o.get("stage")} for o in outputs],
            "message": "This stage has output but no accepted item yet. A valid import is not an approval: accept the verified output or request a targeted revision.",
        }
    next_stage = _next_guided_stage(session, stage_id)
    return {"action": "advance", "stage": stage_id, "next_stage": next_stage, "message": "Stage accepted. Move to the next production stage."}


def advance_session(session_path: Path, force: bool = False) -> dict:
    session_path = session_file(session_path)
    session = load_session(session_path)
    nxt = next_step(session_path)
    if nxt.get("action") != "advance" and not force:
        return nxt
    target = nxt.get("next_stage") or _next_guided_stage(session, nxt.get("stage", session.get("current_stage")))
    if not target:
        return {"action": "complete", "stage": session.get("current_stage"), "message": "No further guided stage remains."}
    session["current_stage"] = target
    session.setdefault("history", []).append({"created": _now(), "kind": "advance", "from": nxt.get("stage"), "to": target, "forced": bool(force)})
    session["updated"] = _now()
    _write_atomic(session_path, _clean(session))
    return {"action": "advanced", "stage": target, "next": next_step(session_path), "session": session}


def _output_ref(output: dict, include_content: bool = True) -> dict:
    ref = {key: output.get(key) for key in ("id", "stage", "shot", "kind", "contract_status", "source_url", "path") if output.get(key)}
    if include_content and output.get("content"):
        ref["content"] = _truncate(output.get("content"))
    return ref


def _recent_outputs(session: dict, stage: str | None = None) -> list:
    return [_output_ref(output) for output in session.get("outputs", []) if stage is None or output.get("stage") == stage]


def _shots(session: dict) -> list:
    if session.get("shots"):return session["shots"]
    shots=[]
    for output in session.get("outputs",[]):
        if output.get("stage")=="shotlist" and output.get("kind")=="text" and output.get("content"):
            try:
                data=json.loads(output["content"])
                if isinstance(data,list):return data
                if isinstance(data,dict):
                    if data.get("contract")==OUTPUT_CONTRACT:
                        inner=(data.get("data") or {}).get("shots")
                        if isinstance(inner,list):return inner
                    if isinstance(data.get("shots"),list):return data["shots"]
            except ValueError:pass
    return shots


def _truncate(value, limit: int = 5000) -> str:
    text = str(value or "")
    return text if len(text) <= limit else text[:limit] + "\n...[truncated]"


def _context_outputs(session: dict, stage_id: str) -> list:
    """Prior-stage material that later prompts are allowed to use."""
    index = _stage_index(stage_id)
    result = []
    for prior in STAGE_ORDER[:index]:
        outputs = [o for o in session.get("outputs", []) if o.get("stage") == prior]
        if not outputs:
            continue
        # Prefer accepted outputs, then the most recent submissions.
        outputs = sorted(outputs, key=lambda o: (bool(o.get("approved")), o.get("created") or 0), reverse=True)[:3]
        for output in reversed(outputs):
            result.append({
                "stage": prior,
                "shot": output.get("shot"),
                "kind": output.get("kind"),
                "approved": bool(output.get("approved")),
                "content": _truncate(output.get("content")),
                "source_url": output.get("source_url"),
                "path": output.get("path"),
            })
    return result


def build_stage_input(session: dict, stage_id: str, shot_id: str = "", app: str | None = None, mode: str = "handoff") -> dict:
    """Build the standard pure-JSON request sent to the external AI."""
    stage = _stage(session, stage_id)
    app = app or session.get("app", "chatgpt")
    profile = APP_PROFILES.get(app, APP_PROFILES["other"])
    shots = _shots(session)
    shot = None
    if shot_id:
        matches = [s for s in shots if str(s.get("id", s.get("shot_id", ""))) == shot_id or str(s.get("shot_number", "")) == shot_id]
        if shots and len(matches) != 1:
            raise ValueError("Unknown or ambiguous shot: " + shot_id)
        shot = matches[0] if len(matches) == 1 else {"id": shot_id}
    if mode not in ("handoff", "in_chat"):
        raise ValueError("Unsupported prompt mode: " + mode)
    context = {
        "goal": session.get("goal") or session.get("prompt"),
        "prompt": session.get("prompt"),
        "style": session.get("style"),
        "duration_seconds": session.get("duration_seconds"),
        "aspect_ratio": session.get("aspect_ratio"),
        "output_type": session.get("output_type"),
        "approved_outputs": [
            _output_ref(o)
            for o in session.get("outputs", []) if o.get("approved")
        ],
        "recent_stage_outputs": _recent_outputs(session, stage_id)[-3:],
        "previous_stage_outputs": _context_outputs(session, stage_id),
        "shotlist": shots,
        "questions": questions(session, stage_id),
    }
    requirements = [
        "Return exactly one JSON object matching response.schema: no Markdown, no code fences, and no prose outside the JSON.",
        "Set contract, contract_version, stage, and status exactly as allowed; put the stage deliverable in data.",
        "Use assumptions, warnings, and open_questions for uncertainty instead of inventing facts or sources.",
        "Never include approval, acceptance, or release fields; a human approves separately.",
        "Return practical, specific, copy-ready values inside the JSON, not vague advice.",
        "Preserve stable shot IDs and list unchanged shots when revising.",
        "Invent original content where allowed; disclose approximations, unsupported app features, and assumptions.",
        "Separate facts/sources from fiction; flag claims, rights, consent, and fact-check status.",
        "Give exact per-shot prompts and settings where relevant.",
    ]
    if mode == "in_chat":
        requirements.append("You are the production assistant in this chat. Do the work now and produce the stage output directly; do not tell the user to paste this prompt into another chat.")
    envelope = {
        "contract": INPUT_CONTRACT,
        "contract_version": CONTRACT_VERSION,
        "stage": stage_id,
        "mode": mode,
        "session": {"id": session.get("id"), "app": app, "brief": session.get("brief", {}), "answers": session.get("answers", {})},
        "task": {
            "title": stage["title"],
            "purpose": stage["purpose"],
            "output_contract": stage["output"],
            "requirements": requirements,
            "guardrails": list(GUARDRAILS),
        },
        "context": context,
        "shot": shot,
        "response": {
            "contract": OUTPUT_CONTRACT,
            "contract_version": CONTRACT_VERSION,
            "statuses": list(OUTPUT_STATUSES),
            "schema": stage_output_schema(stage_id),
        },
    }
    validate_stage_input(envelope, stage_id)
    return envelope


def prompt_pack(session: dict, stage_id: str, shot_id: str = "", app: str | None = None, mode: str = "handoff") -> dict:
    stage = _stage(session, stage_id)
    app = app or session.get("app", "chatgpt")
    profile = APP_PROFILES.get(app, APP_PROFILES["other"])
    envelope = build_stage_input(session, stage_id, shot_id, app, mode)
    prompt = json.dumps(envelope, indent=2, ensure_ascii=False)
    per_shot = stage_id in ("storyboard", "shotlist", "mockups", "production", "render", "review", "revision")
    return {
        "stage": stage_id,
        "title": stage["title"],
        "app": app,
        "app_name": profile["name"],
        "setup": profile["setup"],
        "handoff": profile["handoff"],
        "prompt": _secret_safe_text(prompt),
        "copy_prompt": _secret_safe_text(prompt),
        "output_contract": stage["output"],
        "input": envelope,
        "response_schema": envelope["response"]["schema"],
        "schema": envelope["response"]["schema"]["properties"]["data"],
        "shot": envelope["shot"],
        "per_shot": per_shot,
        "mode": mode,
        "questions": envelope["context"]["questions"],
        "limitations": profile.get("note", ""),
    }


def shot_prompts(session: dict, app: str | None = None) -> list:
    app=app or session.get("app","google-flow");shots=_shots(session);output=[]
    if not shots:
        return [{"status":"needs_shotlist","message":"No shotlist yet. Produce a shotlist JSON contract, then import its validated stage-output envelope in step 5. The agent can invent shots once concept, duration, and style are known.","prompt":prompt_pack(session,"shotlist",app=app)["prompt"]}]
    for index,shot in enumerate(shots,1):
        shot_id=str(shot.get("id") or shot.get("shot_id") or f"shot-{index:02d}")
        pack=prompt_pack(session,"production",shot_id,app=app)
        pack["stage_title"]=pack.get("title");pack["title"]=shot.get("title") or shot.get("on_screen") or shot.get("purpose") or shot_id
        pack["shot_detail"]=pack.get("shot");pack["shot"]=shot_id
        output.append({"shot_number":index,**pack})
    return output


def handle_message(session_path: Path, message: str, provider=None, stage: str | None = None, app: str | None = None, mode: str = "handoff") -> dict:
    _secret_safe_text(message)
    if not message.strip(): raise ValueError("message required")
    session_path = session_file(session_path)
    session = _read(session_path)
    _upgrade_session(session)
    stage_id = stage or session.get("current_stage", "intent")
    _stage(session, stage_id)
    session["conversation"].append({"role": "user", "created": _now(), "content": message})
    pack = prompt_pack(session, stage_id, app=app or session.get("app"), mode=mode)
    q = questions(session, stage_id)
    source = "local-guide"
    if provider:
        response = provider.generate({
            "task": "assisted_production_conversation",
            "message": message,
            "stage": stage_id,
            "mode": mode,
            "context": session,
            "questions": q,
            "prompt_pack": pack,
            "output_schema": {
                "message": "string",
                "prompt": "optional JSON input contract string",
                "next_stage": "optional stage id",
                "stage_output": "optional reeler.assisted.stage-output envelope to record as this stage output",
                "revision_requests": "optional list",
            },
        })
        if not isinstance(response, dict) or not isinstance(response.get("message"), str):
            raise ValueError("Provider must return message")
        _clean(response)
        reply = response["message"]
        source = type(provider).__name__
        if response.get("prompt"):
            pack["prompt"] = pack["copy_prompt"] = _secret_safe_text(response["prompt"])
        next_stage = response.get("next_stage") or stage_id
        if next_stage not in {s["id"] for s in session["stages"]}:
            raise ValueError("Provider returned unknown stage")
    else:
        if q["missing_required"]:
            missing = "\n".join(f"- {item['question']}" for item in q["missing_required"])
            reply = (
                f"**{_stage(session, stage_id)['title']}**\n\n"
                "Before I can produce a reliable prompt, answer these required questions:\n\n"
                f"{missing}\n\n"
                "Use the guidance below, then record each answer with `answer` or the web interview form."
            )
        else:
            app_key = app or session.get("app", "chatgpt")
            app_name = APP_PROFILES.get(app_key, APP_PROFILES["other"])["name"]
            guidance = "You are in in-chat mode: produce the stage output directly." if mode == "in_chat" else f"Use the prompt below in **{app_name}**."
            reply = (
                f"**{_stage(session, stage_id)['title']}**\n\n"
                f"{guidance} "
                "Paste only licensed references; don’t paste secrets. When output returns, add it with source, model/app, settings, rights/consent, and what needs revision. Accept the specific shot/output before treating it as final.\n\n"
                "Accepted shots remain unchanged; revise only named issues into fresh outputs."
            )
        next_stage = stage_id
    session["conversation"].append({"role": "assistant", "created": _now(), "content": reply, "stage": stage_id, "source": source, "prompt": pack["prompt"]})
    session["current_stage"] = next_stage
    session["last_prompt"] = pack
    session["updated"] = _now()
    session.setdefault("history", []).append({"created": _now(), "kind": "message", "stage": stage_id, "message": message})
    _write_atomic(session_path, _clean(session))
    return {"message": reply, "prompt": pack, "suggested_prompt": pack["prompt"], "stage": stage_id, "next_stage": next_stage, "source": source, "questions": q, "next": next_step(session_path), "session": session}


def _sha256(path: Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _media_probe(path: Path) -> dict:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"status": "unavailable", "note": "ffprobe not installed"}
    try:
        raw = subprocess.check_output(
            [ffprobe, "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,duration", "-of", "json", str(path)],
            text=True, timeout=30, stderr=subprocess.DEVNULL,
        )
        data = json.loads(raw); streams = data.get("streams", [])
        return {
            "status": "checked", "duration": (data.get("format") or {}).get("duration"), "streams": streams,
            "has_video": any(s.get("codec_type") == "video" for s in streams),
            "has_audio": any(s.get("codec_type") == "audio" for s in streams),
        }
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {"status": "failed", "error": type(exc).__name__}


def _safe_name(value: str) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value or "")).strip(".-")
    return name[:96] or "artifact"


def _store_artifact(root: Path, local: Path, stage: str, shot: str, digest: str) -> str:
    folder = root / "artifacts" / _safe_name(stage) / _safe_name(shot or "stage")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (digest[:12] + "-" + _safe_name(local.name))
    relative = target.relative_to(root).as_posix()
    if target.is_file() and _sha256(target) == digest:
        return relative
    free = shutil.disk_usage(root).free
    needed = local.stat().st_size
    if free < needed + 64 * 1024 * 1024:
        raise ValueError("Not enough free space to copy the artifact into the session")
    temporary = target.with_name(target.name + ".tmp-" + uuid.uuid4().hex)
    try:
        shutil.copyfile(local, temporary)
        if _sha256(temporary) != digest:
            raise ValueError("Artifact copy checksum mismatch")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return relative


def _resolve_input_path(root: Path, value: str) -> Path:
    """Resolve a user-supplied input path without breaking session-relative paths."""
    path = Path(str(value)).expanduser()
    if path.is_absolute():
        return path.resolve()
    cwd_candidate = (Path.cwd() / path).resolve()
    if cwd_candidate.is_file():
        return cwd_candidate
    return (root / path).resolve()


def _artifact_path(session_path: Path, output: dict) -> Path | None:
    value = output.get("path")
    if not value:
        return None
    path = Path(str(value)).expanduser()
    root = session_file(session_path).parent.resolve()
    if not path.is_absolute():
        path = (root / path).resolve()
    else:
        path = path.resolve()
    return path


def _normalize_shots(payload) -> list:
    if isinstance(payload, dict):
        payload = payload.get("shots")
    if not isinstance(payload, list) or not payload:
        raise ValueError("Shotlist must be a non-empty list or an object with a shots list")
    if len(payload) > 200:
        raise ValueError("Shotlist is limited to 200 shots")
    shots = []
    seen = set()
    for index, raw in enumerate(payload, 1):
        if not isinstance(raw, dict):
            raise ValueError("Each shot must be an object")
        shot = dict(raw)
        number = shot.get("shot_number", index)
        try:
            number = int(number)
        except (TypeError, ValueError):
            number = index
        shot_id = str(shot.get("id") or shot.get("shot_id") or f"shot_{number:02d}")
        if shot_id in seen:
            raise ValueError("Duplicate shot id: " + shot_id)
        seen.add(shot_id)
        shot["id"] = shot_id
        shot["shot_number"] = number
        for key, default in (
            ("title", shot.get("purpose") or shot_id),
            ("purpose", ""),
            ("duration_seconds", shot.get("seconds") or shot.get("duration") or 0),
            ("camera", ""),
            ("location", ""),
            ("characters", []),
            ("action", ""),
            ("audio", ""),
            ("negative", ""),
            ("reference_images", []),
            ("prompt", ""),
        ):
            shot.setdefault(key, default)
        if not isinstance(shot["characters"], list):
            shot["characters"] = [str(shot["characters"])]
        if not isinstance(shot["reference_images"], list):
            shot["reference_images"] = [str(shot["reference_images"])]
        _secret_safe_text(json.dumps(shot, ensure_ascii=False))
        shots.append(shot)
    return shots


def add_output(
    session_path: Path,
    stage: str,
    kind: str = "text",
    content: str = "",
    path: str = "",
    source_url: str = "",
    shot: str = "",
    provider: str = "",
    model: str = "",
    rights: str = "pending",
    consent: str = "pending",
    source: str = "",
    notes: str = "",
    audio_kind: str = "",
    copy: bool = True,
    shots: list | None = None,
    contract: dict | None = None,
) -> dict:
    _secret_safe_text(content);_secret_safe_text(source_url);_secret_safe_text(source);_secret_safe_text(notes);_secret_safe_text(provider);_secret_safe_text(model)
    if kind not in ("text","image","video","audio","transcript","file","prompt","url"):raise ValueError("Unsupported output kind")
    session_file_path=session_file(session_path);session=_read(session_file_path);_upgrade_session(session);_stage(session,stage)
    root=session_file_path.parent.resolve()
    if rights not in ("pending","original","licensed","public-domain","generated-provider-terms","approved","not-required","unknown"):raise ValueError("Unsupported rights status")
    if consent not in ("pending","approved","script-provided","not-required","unknown"):raise ValueError("Unsupported consent status")
    if audio_kind and audio_kind not in ("voiceover","tts","music","ambience","foley","sfx"):raise ValueError("Unsupported audio kind")
    output = {
        "id":uuid.uuid4().hex,"created":_now(),"stage":stage,"shot":shot or None,"kind":kind,
        "content":content or None,"path":None,"source_url":source_url or None,"provider":provider or session.get("app"),"model":model or None,
        "rights":rights,"consent":consent,"source":source or None,"notes":notes or None,"approved":False,"visual_approval":"pending","factual_verification":"not_checked","renderer":"external-ai","blender_used":False,
        "audio_kind":audio_kind or ("voiceover" if kind=="audio" else None),
    }
    artifact=None
    if path:
        local=_resolve_input_path(root,path)
        if not local.is_file():raise ValueError("Output file does not exist: " + str(local))
        digest=_sha256(local)
        if copy:
            try:relative=local.relative_to(root).as_posix()
            except ValueError:relative=_store_artifact(root,local,stage,shot,digest)
            else:
                if not relative.startswith("artifacts/"):
                    relative=_store_artifact(root,local,stage,shot,digest)
        else:
            try:relative=local.relative_to(root).as_posix()
            except ValueError:raise ValueError("Uncopied artifacts must be inside the assisted session") from None
        artifact = {"path":relative,"sha256":digest,"bytes":local.stat().st_size,"kind":kind,"stage":stage,"shot":shot or None,"source_name":local.name}
        if kind in ("video","audio","image"):artifact["probe"]=_media_probe(local)
        output["path"]=relative;output["sha256"]=artifact["sha256"];output["bytes"]=artifact["bytes"]
        output["probe"]=artifact.get("probe")
        output["artifact_verification"]="checksum" + (" + ffprobe" if artifact.get("probe",{}).get("status")=="checked" else "")
        session.setdefault("artifacts",[]).append(artifact)
    if source_url:
        if not source_url.startswith(("https://","http://")):raise ValueError("source_url must be http(s)")
        output["artifact_verification"]="url recorded; content + rights not independently verified"
    if content:output["artifact_verification"]="content recorded; factual + visual verification pending"
    if shots is not None:
        session["shots"]=shots
        output["shots_imported"]=len(shots)
        output["artifact_verification"]="shotlist contract validated; visual + provider feasibility pending"
    if contract:
        output["contract"]=contract.get("contract")
        output["contract_version"]=contract.get("contract_version")
        output["contract_status"]="valid"
        output["stage_data"]=contract.get("data")
    if shot:
        session.setdefault("shot_approvals",{}).setdefault(str(shot),{"status":"pending","output_ids":[],"approved_at":None})
    session.setdefault("outputs",[]).append(output);session.setdefault("artifacts",[]);_stage(session,stage)["outputs"].append(output["id"]);_stage(session,stage)["status"]="output_added"
    provenance={"output_id":output["id"],"stage":stage,"shot":shot or None,"provider":output["provider"],"model":model or None,"source":source or source_url or (Path(path).name if path else None),"rights":rights,"consent":consent,"created":_now()}
    session.setdefault("provenance",[]).append(provenance);session["updated"]=_now();session.setdefault("history",[]).append({"created":_now(),"kind":"output","stage":stage,"output_id":output["id"]})
    _write_atomic(session_file_path,_clean(session));return output


def _read_stage_payload(session_path: Path, content="", payload=None, path: str = ""):
    if payload is not None:
        return payload
    raw = content
    if not str(raw or "").strip() and path:
        root = session_file(session_path).parent.resolve()
        raw = _resolve_input_path(root, path).read_text(encoding="utf-8")
    return parse_contract_json(raw)


def _validated_stage_output(session_path: Path, stage: str, content="", payload=None, path: str = "") -> dict:
    _stage_index(stage)
    envelope = validate_stage_output(_read_stage_payload(session_path, content, payload, path), stage)
    if stage == "shotlist":
        try:
            envelope["data"]["shots"] = _normalize_shots(envelope["data"].get("shots"))
        except ValueError as exc:
            raise ContractError(str(exc), [{"path": "$.data.shots", "code": "shotlist", "message": str(exc)}]) from None
    return envelope


def validate_stage_output_import(session_path: Path, stage: str, content="", payload=None, path: str = "") -> dict:
    """Validate a stage output against its contract without writing anything."""
    envelope = _validated_stage_output(session_path, stage, content, payload, path)
    result = {
        "ok": True,
        "stage": stage,
        "contract": envelope["contract"],
        "contract_version": envelope["contract_version"],
        "status": envelope["status"],
        "summary": envelope["summary"],
        "stage_data": envelope["data"],
        "envelope": envelope,
    }
    if stage == "shotlist":
        result["shot_count"] = len(envelope["data"]["shots"])
    return result


def import_stage_output(session_path: Path, stage: str, content="", payload=None, **kwargs) -> dict:
    """Strict stage-output intake: validate the standard envelope before writing."""
    envelope = _validated_stage_output(session_path, stage, content, payload, kwargs.get("path", ""))
    shots = envelope["data"].get("shots") if stage == "shotlist" else None
    contract = {
        "contract": envelope["contract"],
        "contract_version": envelope["contract_version"],
        "stage": envelope["stage"],
        "status": envelope["status"],
        "summary": envelope["summary"],
        "data": envelope["data"],
    }
    output = add_output(
        session_path, stage, kind=kwargs.pop("kind", "text"),
        content=json.dumps(envelope, indent=2, ensure_ascii=False),
        shots=shots, contract=contract, **kwargs,
    )
    session = load_session(session_path)
    return {
        "output": output,
        "shots": session.get("shots", []),
        "stage_data": envelope["data"],
        "contract": {key: value for key, value in contract.items() if key != "data"},
        "session": session,
    }


def _artifact_url(session_id: str, output: dict) -> str | None:
    path=output.get("path")
    if not path:return None
    return "/assisted/" + session_id + "/" + str(path).replace(os.sep,"/").lstrip("/")


def _snapshot_session(session_path: Path, revision_id: str) -> str:
    root = session_file(session_path).parent
    target = root / "revisions" / revision_id / "session.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    _write_atomic(target, _clean(load_session(session_path)))
    return target.relative_to(root).as_posix()


def revise(session_path: Path, message: str, stage: str = "review", shot: str = "", mode: str = "handoff") -> dict:
    _secret_safe_text(message)
    session_file_path = session_file(session_path)
    session = load_session(session_file_path)
    _stage(session, stage)
    revision = {"id":uuid.uuid4().hex,"created":_now(),"stage":stage,"shot":shot or None,"request":message,"scope":"targeted; preserve accepted outputs + stable shot ids; render fresh; preserve baseline","status":"requested","snapshot":None}
    revision["snapshot"] = _snapshot_session(session_file_path, revision["id"])
    targeted = [o for o in session.get("outputs", []) if (not shot or o.get("shot") == shot)]
    for output in targeted:
        if shot or output.get("stage") in ("production", "render", "review"):
            output["approved"] = False
            output["visual_approval"] = "revision_requested"
            output["approval_note"] = message
    if shot:
        session.setdefault("shot_approvals", {}).setdefault(shot, {"status": "pending", "output_ids": [], "approved_at": None})
        session["shot_approvals"][shot]["status"] = "revision_requested"
    session.setdefault("revision_requests", []).append(revision)
    session["current_stage"] = "revision"
    session["approvals"]["visual"] = False
    session["approvals"]["audio"] = False
    session["approvals"]["render"] = False
    session["approvals"]["release"] = False
    session.setdefault("history", []).append({"created":_now(),"kind":"revision","revision_id":revision["id"],"message":message})
    session["updated"] = _now()
    _write_atomic(session_file_path, _clean(session))
    pack = prompt_pack(session, "revision", shot, session.get("app"), mode=mode)
    return {"revision":revision,"snapshot":revision["snapshot"],"prompt":pack["prompt"],"prompt_pack":pack,"next":next_step(session_file_path)}


def approve_output(session_path: Path, output_id: str, approved: bool = True, note: str = "", reviewer: str = "") -> dict:
    session_file_path = session_file(session_path)
    session = load_session(session_file_path)
    _secret_safe_text(note); _secret_safe_text(reviewer)
    output = next((item for item in session.get("outputs", []) if item.get("id") == output_id), None)
    if output is None:
        raise ValueError("Unknown output: " + output_id)
    output["approved"] = bool(approved)
    output["approved_at"] = _now() if approved else None
    output["approval_note"] = note or None
    output["visual_approval"] = "approved" if approved else "rejected"
    if reviewer:
        session["reviewer"] = reviewer
        session["reviewed_at"] = _now()
    if output.get("shot"):
        shot = str(output["shot"])
        record = session.setdefault("shot_approvals", {}).setdefault(shot, {"status": "pending", "output_ids": [], "approved_at": None})
        output_ids = set(record.get("output_ids") or [])
        if approved:
            output_ids.add(output_id)
            record["status"] = "accepted"
            record["approved_at"] = _now()
            record["reviewer"] = reviewer or session.get("reviewer") or ""
        else:
            output_ids.discard(output_id)
            record["status"] = "revision_requested"
        record["output_ids"] = sorted(output_ids)
    if not approved:
        session["approvals"]["visual"] = False
        session["approvals"]["render"] = False
        session["approvals"]["release"] = False
    session.setdefault("history", []).append({"created":_now(),"kind":"output_approval","output_id":output_id,"approved":bool(approved),"shot":output.get("shot"),"reviewer":reviewer or None})
    session["updated"] = _now()
    _write_atomic(session_file_path, _clean(session))
    return {"output": output, "shot_approval": session.get("shot_approvals", {}).get(str(output.get("shot"))) if output.get("shot") else None, "evaluation": evaluate(session_file_path), "next": next_step(session_file_path)}


def approve_shot(session_path: Path, shot: str, note: str = "", reviewer: str = "") -> dict:
    session = load_session(session_path)
    outputs = [item for item in session.get("outputs", []) if item.get("shot") == shot]
    if not outputs:
        raise ValueError("No outputs recorded for shot: " + shot)
    approved = []
    for output in outputs:
        approved.append(approve_output(session_path, output["id"], True, note, reviewer)["output"]["id"])
    return {"shot": shot, "approved_output_ids": approved, "evaluation": evaluate(session_path), "next": next_step(session_path)}


def set_rights(session_path: Path, **values) -> dict:
    """Update explicit rights/consent/disclosure metadata. Nothing is approved here."""
    session_file_path = session_file(session_path)
    session = load_session(session_file_path)
    rights = session.setdefault("rights", {})
    allowed = {"third_party", "attribution", "voice_consent", "music_license", "image_video_rights", "ai_disclosure", "disclosure_text", "status", "disclosure"}
    for key, value in values.items():
        if key not in allowed:
            raise ValueError("Unsupported rights field: " + key)
        if key == "ai_disclosure" and value is not None and not isinstance(value, bool):
            raise ValueError("ai_disclosure must be true, false, or null")
        if key in ("third_party", "attribution") and not isinstance(value, list):
            raise ValueError(key + " must be a list")
        if key == "third_party":
            value = [dict(item) if isinstance(item, dict) else {"name": str(item), "license": "pending", "source": ""} for item in value]
        _secret_safe_text(json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value)
        rights[key] = value
    if rights.get("ai_disclosure") is not None:
        brief = session.setdefault("brief", {})
        brief["disclosure_required"] = rights["ai_disclosure"]
    session.setdefault("history", []).append({"created": _now(), "kind": "rights_update", "fields": sorted(values)})
    session["updated"] = _now()
    _write_atomic(session_file_path, _clean(session))
    return {"rights": rights, "evaluation": evaluate(session_file_path), "next": next_step(session_file_path)}


def approve(session_path: Path, research=False,factual=False,rights=False,voice_consent=False,visual=False,audio=False,render=False,captions=False,release=False, shot: str = "", reviewer: str = "", note: str = "", music=False) -> dict:
    session_file_path=session_file(session_path)
    session=load_session(session_file_path)
    updates={"research":research,"factual":factual,"rights":rights,"voice_consent":voice_consent,"visual":visual,"audio":audio,"render":render,"captions":captions,"release":release}
    if shot and not any(updates.values()) and not music:
        return approve_shot(session_file_path, shot, note=note, reviewer=reviewer)
    for key,value in updates.items():
        if value:session["approvals"][key]=True
    if research:session["research"]["status"]="approved"
    if rights:session["rights"]["status"]="approved"
    if voice_consent:session["rights"]["voice_consent"]="approved"
    if music:
        session["rights"]["music_license"]="approved"
        session["approvals"]["music"]=True
    if reviewer:
        session["reviewer"]=reviewer
        session["reviewed_at"]=_now()
    session.setdefault("history",[]).append({"created":_now(),"kind":"approval","approvals":[k for k,v in updates.items() if v],"shot":shot or None,"reviewer":reviewer or None,"note":_secret_safe_text("Explicit human approval recorded; does not independently verify truth, rights, audio, or visuals." if not note else note)})
    session["updated"]=_now();_write_atomic(session_file_path,_clean(session));return evaluate(session_path)


def _license_for_output(output: dict) -> str:
    value = output.get("rights")
    return value if value in release_mod.FINAL_LICENSES else "pending"


def _source_for_output(output: dict) -> str:
    return str(output.get("source") or output.get("provider") or output.get("model") or "").strip()


def _consent_for_output(output: dict) -> str:
    value = output.get("consent")
    return value if value in release_mod.FINAL_CONSENTS else "pending"


def build_release(session_path: Path) -> dict:
    """Build the release manifest from recorded outputs and human approvals."""
    session = load_session(session_path)
    root = session_file(session_path).parent.resolve()
    assets = []
    audio = []
    for output in session.get("outputs", []):
        if not output.get("path"):
            continue
        kind = output.get("kind")
        if kind not in ("image", "video", "audio", "file"):
            continue
        entry = {
            "id": output.get("id"),
            "kind": kind,
            "license": _license_for_output(output),
            "source": _source_for_output(output),
            "path": output.get("path"),
            "sha256": output.get("sha256"),
        }
        if kind == "audio":
            entry["kind"] = output.get("audio_kind") or "voiceover"
            entry["consent"] = _consent_for_output(output)
            audio.append(entry)
        else:
            assets.append(entry)
    third_party = []
    for item in (session.get("rights") or {}).get("third_party", []):
        if isinstance(item, dict):
            third_party.append(dict(item))
        elif item:
            third_party.append({"name": str(item), "license": "pending", "source": ""})
    rights = session.get("rights") or {}
    approvals = session.get("approvals") or {}
    release = release_mod.new_release(
        session.get("goal") or session.get("prompt") or "Assisted production",
        assets=assets,
        audio=audio,
        third_party=third_party,
        ai_disclosure=rights.get("ai_disclosure"),
        disclosure_text=rights.get("disclosure_text") or "",
        reviewer=session.get("reviewer") or "",
        rights_approval="approved" if approvals.get("rights") else "pending",
        voice_consent_approval="approved" if approvals.get("voice_consent") else "pending",
        music_approval="approved" if (rights.get("music_license") == "approved" or approvals.get("music")) else "pending",
        notes=["Built from assisted-mode outputs. Checksums and metadata are not visual, factual, rights, or audio approval."],
    )
    final_paths = []
    for output in session.get("outputs", []):
        if output.get("stage") not in ("render", "final"):
            continue
        if output.get("kind") not in ("video", "image", "file"):
            continue
        path = _artifact_path(session_file(session_path), output)
        if path:
            final_paths.append(path)
    release_mod.record_outputs(release, final_paths, root=root)
    return release


def evaluate(session_path: Path) -> dict:
    session = load_session(session_file(session_path))
    outputs = session.get("outputs", [])
    approvals = session.get("approvals", {})
    def has_stage(stage: str, kinds: tuple | None = None) -> bool:
        return any(
            output.get("stage") == stage
            and (output.get("content") or output.get("path") or output.get("source_url"))
            and (kinds is None or output.get("kind") in kinds)
            for output in outputs
        )
    stage_outputs = {
        "research": has_stage("research"),
        "script": has_stage("script"),
        "storyboard": has_stage("storyboard"),
        "shotlist": bool(session.get("shots")) and has_stage("shotlist"),
        "audio": has_stage("audio", ("audio", "file", "url")),
        "production": has_stage("production", ("video", "image", "file", "url")),
        "render": has_stage("render", ("video", "file", "url")),
        "review": has_stage("review"),
    }
    intent_questions = questions(session, "intent")
    required_approvals = ["research", "factual", "rights", "voice_consent", "visual", "audio", "render", "captions", "release"]
    checks = {f"stage_output:{key}": value for key, value in stage_outputs.items()}
    checks["stage_questions:intent"] = intent_questions["complete"]
    checks.update({f"approval:{key}": bool(approvals.get(key)) for key in required_approvals})
    blockers = [name for name, passed in checks.items() if not passed]
    contract_coverage = {
        "contract": OUTPUT_CONTRACT,
        "contract_version": CONTRACT_VERSION,
        "outputs_total": len(outputs),
        "contract_valid": 0,
        "unvalidated": 0,
        "legacy": 0,
        "stages": {},
    }
    for output in outputs:
        status = output.get("contract_status") or "legacy"
        if status not in ("valid", "unvalidated", "legacy"):
            status = "legacy"
        contract_coverage[status if status != "valid" else "contract_valid"] += 1
        stage_id = str(output.get("stage") or "unknown")
        record = contract_coverage["stages"].setdefault(stage_id, {"outputs": 0, "contract_valid": 0, "unvalidated": 0, "legacy": 0})
        record["outputs"] += 1
        record["contract_valid" if status == "valid" else status] += 1
    release = build_release(session_file(session_path))
    release_result = release_mod.evaluate_release(release)
    if release_result["release_gate"] != "pass":
        blockers.extend("release:" + item["code"] for item in release_result["blockers"])
    ready = not blockers
    return {
        "mode":"assisted-ai","renderer":"external-ai","blender_used":False,
        "checks":checks,"blockers":blockers,"ready_to_publish":ready,
        "release_gate":release_result["release_gate"],"release_checks":release_result["checks"],
        "release_blockers":release_result["blockers"],
        "contract_coverage":contract_coverage,
        "visual_approval":"approved" if approvals.get("visual") else "pending",
        "factual_approval":"approved" if approvals.get("factual") else "pending",
        "rights_approval":"approved" if approvals.get("rights") else "pending",
        "shot_approvals":session.get("shot_approvals",{}),
        "reviewer":session.get("reviewer") or None,
        "notes":["Checks track recorded outputs + explicit human approvals; they don’t independently verify facts, rights, generated quality, audio sync, or visual correctness.","No Blender output is claimed."],
        "release":release,
        "session":session,
    }


def package_session(session_path: Path, dest: Path, require_release: bool = False) -> dict:
    """Create a portable assisted-production bundle without overwriting output."""
    session_file_path = session_file(session_path)
    root = session_file_path.parent.resolve()
    dest = Path(dest).absolute()
    if dest.exists():
        raise FileExistsError("Output exists: " + str(dest))
    session = load_session(session_file_path)
    evaluation = evaluate(session_file_path)
    if require_release and not evaluation["ready_to_publish"]:
        reasons = ", ".join(evaluation["blockers"][:8]) or "release gate failed"
        raise ValueError("Assisted release gate failed: " + reasons)
    home = str(Path.home()); cwd = str(Path.cwd())
    portable = package_mod.sanitize(session, home, cwd, [str(root)])
    dest.parent.mkdir(parents=True, exist_ok=True)
    temporary = dest.parent / (dest.name + ".tmp-" + uuid.uuid4().hex)
    temporary.mkdir()
    try:
        (temporary / "session.json").write_text(json.dumps(portable, indent=2, ensure_ascii=False) + "\n")
        (temporary / "questions.json").write_text(json.dumps(questions(session, session.get("current_stage", "intent")), indent=2, ensure_ascii=False) + "\n")
        release = build_release(session_file_path)
        (temporary / "release.json").write_text(json.dumps(release, indent=2, ensure_ascii=False) + "\n")
        summary = {key: value for key, value in evaluation.items() if key not in ("session", "release")}
        (temporary / "evaluation.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
        (temporary / "provenance.json").write_text(json.dumps(session.get("provenance", []), indent=2, ensure_ascii=False) + "\n")
        transcript = "# Assisted production transcript\n\n"
        for message in session.get("conversation", []):
            transcript += f"## {message.get('role', 'unknown')} — {message.get('created', '')}\n\n{message.get('content', '')}\n\n"
        (temporary / "transcript.md").write_text(transcript)
        for name in ("artifacts", "review", "revisions"):
            source = root / name
            if source.is_dir():
                shutil.copytree(source, temporary / name, ignore=shutil.ignore_patterns("*.tmp", "__pycache__"))
        for path in sorted((temporary / "revisions").rglob("*.json")) if (temporary / "revisions").is_dir() else []:
            try:
                data = json.loads(path.read_text())
            except ValueError:
                continue
            path.write_text(json.dumps(package_mod.sanitize(data, home, cwd, [str(root)]), indent=2, ensure_ascii=False) + "\n")
        (temporary / "README.md").write_text(
            "# Assisted production package\n\n"
            "This bundle contains the assisted-mode session, returned artifacts, provenance, review evidence, and release manifest.\n"
            "It does not claim visual, factual, rights, consent, audio-sync, or release approval. Review the manifest and actual media before publishing.\n"
        )
        (temporary / "REPRODUCTION.md").write_text(
            "# Reproduce\n\n"
            "Inspect `session.json`, `questions.json`, `provenance.json`, `review/`, and `release.json`.\n"
            "The session was assembled externally; regenerate media with the recorded provider/model/settings, then compare against the checksummed outputs.\n"
            "Run `verify` before treating the package as releasable.\n"
        )
        package_mod._sanitize_json_tree(temporary, root, home, cwd)
        manifest_files = []
        for path in sorted(temporary.rglob("*")):
            if path.is_file() and path.name != "manifest.json":
                manifest_files.append({"path": path.relative_to(temporary).as_posix(), "sha256": package_mod.sha256(path), "bytes": path.stat().st_size})
        (temporary / "manifest.json").write_text(json.dumps({"schema_version": 1, "files": manifest_files}, indent=2) + "\n")
        temporary.replace(dest)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return {"ok": True, "dest": str(dest), "release_gate": evaluation["release_gate"], "ready_to_publish": evaluation["ready_to_publish"]}


def verify_session_package(bundle: Path, require_release: bool = False) -> dict:
    return package_mod.verify_package(bundle, require_release=require_release)


def _local_media_outputs(session: dict, session_file_path: Path) -> list:
    result = []
    shot_order = {}
    for index, shot in enumerate(session.get("shots", []), 1):
        shot_order[str(shot.get("id"))] = index
    for output in session.get("outputs", []):
        if output.get("stage") not in ("production", "render"):
            continue
        if output.get("kind") not in ("video", "file") or not output.get("path"):
            continue
        path = _artifact_path(session_file_path, output)
        if path and path.is_file():
            result.append((shot_order.get(str(output.get("shot")), 9999), output, path))
    result.sort(key=lambda item: (item[0], item[1].get("created") or ""))
    return result


def assemble_session(session_path: Path) -> dict:
    """Concatenate returned shot videos with FFmpeg and publish a local review page."""
    session_file_path = session_file(session_path)
    root = session_file_path.parent.resolve()
    session = load_session(session_file_path)
    clips = _local_media_outputs(session, session_file_path)
    if not clips:
        raise ValueError("No local video outputs to assemble; add returned shot videos first")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("ffmpeg is not installed")
    assembled_dir = root / "assembled"
    assembled_dir.mkdir(parents=True, exist_ok=True)
    output_path = assembled_dir / ("production-" + uuid.uuid4().hex + ".mp4")
    if len(clips) == 1:
        shutil.copyfile(clips[0][2], output_path)
    else:
        concat_file = assembled_dir / ("concat-" + uuid.uuid4().hex + ".txt")
        try:
            lines = []
            for _, _, path in clips:
                escaped = str(path).replace("'", "'\\''")
                lines.append("file '" + escaped + "'")
            concat_file.write_text("\n".join(lines) + "\n")
            command = [ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(output_path)]
            result = subprocess.run(command, text=True, capture_output=True, timeout=600)
            if result.returncode != 0:
                raise ValueError("FFmpeg assembly failed: " + (result.stderr.strip()[-800:] or "unknown error"))
        finally:
            concat_file.unlink(missing_ok=True)
    digest = _sha256(output_path)
    stored_relative = _store_artifact(root, output_path, "render", "", digest)
    output = add_output(
        session_file_path, "render", "video", path=str(root / stored_relative),
        source="local FFmpeg assembly of returned shot videos", rights="original", consent="not-required",
        notes="Local assembly only; not visual, factual, audio-sync, or release approval.",
    )
    shutil.rmtree(assembled_dir, ignore_errors=True)
    review_dir = root / "review"
    review_dir.mkdir(parents=True, exist_ok=True)
    review_html = review_dir / "index.html"
    video_rows = []
    for _, original, path in clips:
        url = "../" + original["path"]
        video_rows.append(f"<section><h2>{html.escape(str(original.get('shot') or original['id']))}</h2><p>{html.escape(str(original.get('notes') or ''))}</p><video controls preload='metadata' src='{html.escape(url)}'></video></section>")
    assembled_url = "../" + output["path"]
    review_html.write_text(
        "<!doctype html><meta charset='utf-8'><title>Assisted review</title>"
        "<style>body{font-family:system-ui;max-width:960px;margin:2rem auto;padding:0 1rem;background:#111;color:#eee}"
        "video{width:100%;background:#000}section{margin:2rem 0;border-top:1px solid #333;padding-top:1rem}</style>"
        f"<h1>{html.escape(session.get('goal') or 'Assisted review')}</h1>"
        "<p>Local assembly and returned artifacts. This is not release, visual, factual, or audio approval.</p>"
        f"<h2>Assembled preview</h2><video controls preload='metadata' src='{html.escape(assembled_url)}'></video>"
        + "".join(video_rows) + "</body>"
    )
    review_data = {
        "assembled_output_id": output["id"],
        "assembled_sha256": output.get("sha256"),
        "assembled_path": output["path"],
        "clips": [{"output_id": original["id"], "shot": original.get("shot"), "path": original["path"], "sha256": original.get("sha256")} for _, original, _ in clips],
        "status": "local assembly; human visual/audio review pending",
    }
    (review_dir / "review.json").write_text(json.dumps(review_data, indent=2) + "\n")
    add_output(session_file_path, "review", "file", path=str(review_html), copy=False, source="local review page", rights="original", consent="not-required", notes="Local review evidence; not approval.")
    session = load_session(session_file_path)
    session["review_page"] = "review/index.html"
    session["updated"] = _now()
    _write_atomic(session_file_path, _clean(session))
    return {"assembled": output, "review_page": "review/index.html", "clips": len(clips), "evaluation": evaluate(session_file_path)}


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest="action",required=True)
    p=sub.add_parser("schema");p.add_argument("--stage",required=True);p.add_argument("--kind",choices=("input","output","data"),default="output")
    p=sub.add_parser("new");p.add_argument("session",type=Path);p.add_argument("--prompt",required=True);p.add_argument("--app",choices=sorted(APP_PROFILES),default="chatgpt");p.add_argument("--style",default="");p.add_argument("--duration",type=int,default=30);p.add_argument("--aspect",default="9:16");p.add_argument("--output-type",default="video")
    p=sub.add_parser("chat");p.add_argument("session",type=Path);p.add_argument("message");p.add_argument("--stage");p.add_argument("--app",choices=sorted(APP_PROFILES));p.add_argument("--mode",choices=("handoff","in_chat"),default="handoff");p.add_argument("--provider");p.add_argument("--model");p.add_argument("--base-url")
    p=sub.add_parser("prompt");p.add_argument("session",type=Path);p.add_argument("stage");p.add_argument("--shot",default="");p.add_argument("--app",choices=sorted(APP_PROFILES));p.add_argument("--mode",choices=("handoff","in_chat"),default="handoff")
    p=sub.add_parser("shots");p.add_argument("session",type=Path);p.add_argument("--app",choices=sorted(APP_PROFILES))
    p=sub.add_parser("questions");p.add_argument("session",type=Path);p.add_argument("--stage")
    p=sub.add_parser("answer");p.add_argument("session",type=Path);p.add_argument("question");p.add_argument("value")
    p=sub.add_parser("rights");p.add_argument("session",type=Path);p.add_argument("--json",dest="rights_json",default="")
    p=sub.add_parser("next");p.add_argument("session",type=Path)
    p=sub.add_parser("advance");p.add_argument("session",type=Path);p.add_argument("--force",action="store_true")
    p=sub.add_parser("add-output");p.add_argument("session",type=Path);p.add_argument("stage");p.add_argument("--kind",default="text");p.add_argument("--content",default="");p.add_argument("--path",default="");p.add_argument("--source-url",default="");p.add_argument("--shot",default="");p.add_argument("--provider",default="");p.add_argument("--model",default="");p.add_argument("--rights",default="pending");p.add_argument("--consent",default="pending");p.add_argument("--source",default="");p.add_argument("--notes",default="");p.add_argument("--audio-kind",default="");p.add_argument("--no-copy",action="store_true")
    p=sub.add_parser("stage-output",aliases=["import"]);p.add_argument("session",type=Path);p.add_argument("stage");p.add_argument("--content",default="");p.add_argument("--json",dest="payload",default="");p.add_argument("--path",default="");p.add_argument("--shot",default="");p.add_argument("--provider",default="");p.add_argument("--model",default="");p.add_argument("--rights",default="pending");p.add_argument("--consent",default="pending");p.add_argument("--source",default="");p.add_argument("--notes",default="");p.add_argument("--audio-kind",default="")
    p=sub.add_parser("revise");p.add_argument("session",type=Path);p.add_argument("message");p.add_argument("--stage",default="review");p.add_argument("--shot",default="");p.add_argument("--mode",choices=("handoff","in_chat"),default="handoff")
    p=sub.add_parser("approve");p.add_argument("session",type=Path);p.add_argument("--research",action="store_true");p.add_argument("--factual",action="store_true");p.add_argument("--rights",action="store_true");p.add_argument("--voice-consent",action="store_true");p.add_argument("--music",action="store_true");p.add_argument("--visual",action="store_true");p.add_argument("--audio",action="store_true");p.add_argument("--render",action="store_true");p.add_argument("--captions",action="store_true");p.add_argument("--release",action="store_true");p.add_argument("--shot",default="");p.add_argument("--reviewer",default="");p.add_argument("--note",default="")
    p=sub.add_parser("approve-output");p.add_argument("session",type=Path);p.add_argument("output_id");p.add_argument("--reject",action="store_true");p.add_argument("--reviewer",default="");p.add_argument("--note",default="")
    p=sub.add_parser("approve-shot");p.add_argument("session",type=Path);p.add_argument("shot");p.add_argument("--reviewer",default="");p.add_argument("--note",default="")
    p=sub.add_parser("assemble");p.add_argument("session",type=Path)
    p=sub.add_parser("package");p.add_argument("session",type=Path);p.add_argument("dest",type=Path);p.add_argument("--require-release",action="store_true")
    p=sub.add_parser("verify");p.add_argument("bundle",type=Path);p.add_argument("--require-release",action="store_true")
    p=sub.add_parser("show");p.add_argument("session",type=Path);p.add_argument("--evaluate",action="store_true");p.add_argument("--next",action="store_true")
    args=parser.parse_args()
    if args.action=="schema":
        if args.kind=="input":result=stage_input_schema(args.stage)
        elif args.kind=="data":result=stage_output_schema(args.stage)["properties"]["data"]
        else:result=stage_output_schema(args.stage)
    elif args.action=="new":result={"session":str(new_session(args.prompt,args.session,args.app,args.style,args.duration,args.aspect,args.output_type))}
    elif args.action=="chat":
        provider=None
        if args.provider:
            if not args.model:raise ValueError("--model required")
            from .providers import create_provider
            provider=create_provider(args.provider,args.model,args.base_url)
        result=handle_message(args.session,args.message,provider=provider,stage=args.stage,app=args.app,mode=args.mode);result.pop("session",None)
    elif args.action=="prompt":result=prompt_pack(load_session(args.session),args.stage,args.shot,args.app,mode=args.mode)
    elif args.action=="shots":result=shot_prompts(load_session(args.session),args.app)
    elif args.action=="questions":result=questions(load_session(args.session),args.stage)
    elif args.action=="answer":result=answer_question(args.session,args.question,args.value)
    elif args.action=="rights":result=set_rights(args.session,**(json.loads(args.rights_json) if args.rights_json else {}))
    elif args.action=="next":result=next_step(args.session)
    elif args.action=="advance":result=advance_session(args.session,args.force)
    elif args.action=="add-output":result=add_output(args.session,args.stage,args.kind,args.content,args.path,args.source_url,args.shot,args.provider,args.model,args.rights,args.consent,args.source,args.notes,args.audio_kind,not args.no_copy)
    elif args.action in ("stage-output","import"):
        payload=json.loads(args.payload) if args.payload else None
        result=import_stage_output(args.session,args.stage,args.content,payload,path=args.path,shot=args.shot,provider=args.provider,model=args.model,rights=args.rights,consent=args.consent,source=args.source,notes=args.notes,audio_kind=args.audio_kind)
    elif args.action=="revise":result=revise(args.session,args.message,args.stage,args.shot,args.mode)
    elif args.action=="approve":result=approve(args.session,args.research,args.factual,args.rights,args.voice_consent,args.visual,args.audio,args.render,args.captions,args.release,args.shot,args.reviewer,args.note,args.music)
    elif args.action=="approve-output":result=approve_output(args.session,args.output_id,not args.reject,args.note,args.reviewer)
    elif args.action=="approve-shot":result=approve_shot(args.session,args.shot,args.note,args.reviewer)
    elif args.action=="assemble":result=assemble_session(args.session)
    elif args.action=="package":result=package_session(args.session,args.dest,args.require_release)
    elif args.action=="verify":result=verify_session_package(args.bundle,args.require_release)
    elif args.action=="show":result=next_step(args.session) if args.next else (evaluate(args.session) if args.evaluate else load_session(args.session))
    if isinstance(result,dict) and "session" in result and args.action!="show":result.pop("session",None)
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=="__main__":main()
