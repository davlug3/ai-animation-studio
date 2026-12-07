"""Conversational assisted production through external AI apps; no Blender required.

This is an explicitly selected output mode, separate from Reeler Blender rendering.
Prompts and artifacts are handed to external apps manually unless a separately
configured provider adapter is supplied. Nothing is auto-driven or silently
substituted for Blender output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import time
import uuid
from pathlib import Path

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


def load_session(session_path: Path) -> dict:return _read(session_file(session_path))
def save_session(session_path: Path, session: dict):_write_atomic(session_file(session_path),_clean(session))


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
    if output_type not in ("video","image","audio","mixed","text"):raise ValueError("Unsupported output type")
    if aspect_ratio not in ("9:16","16:9","1:1","4:5","3:4","auto"):raise ValueError("Unsupported aspect ratio")
    if duration_seconds < 1 or duration_seconds > 3600:raise ValueError("duration_seconds out of range")
    session_path=Path(session_path);target=session_file(session_path)
    if target.exists():raise FileExistsError(f"Output exists: {target}")
    session = {
        "schema_version":1,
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
        "current_stage":"intent",
        "stages":[{**stage,"status":"not_started","outputs":[],"notes":""} for stage in STAGES],
        "shots":[],
        "conversation":[],
        "outputs":[],
        "artifacts":[],
        "research":{"status":"not_checked","claims":[],"sources":[],"factcheck_notes":[]},
        "rights":{"status":"pending","third_party":[],"voice_consent":"pending","music_license":"pending","image_video_rights":"pending","attribution":[],"disclosure":"AI-assisted/generated content disclosure status pending"},
        "approvals":{"research":False,"factual":False,"rights":False,"voice_consent":False,"visual":False,"audio":False,"render":False,"captions":False,"release":False},
        "revision_requests":[],
        "history":[{"created":_now(),"kind":"session_created","message":"Assisted external-AI session created"}],
        "provenance":[],
        "notes":[],
    }
    session["conversation"].append({"role":"assistant","created":_now(),"content":"What would you like to create? Tell me audience, format, length, style, factual vs fiction, available references, and anything that must not change. I’ll guide each production stage and generate copy-ready prompts."})
    _write_atomic(target,_clean(session))
    return target


def _stage(session: dict,stage_id: str) -> dict:
    for stage in session["stages"]:
        if stage["id"]==stage_id:return stage
    raise ValueError("Unknown stage: " + stage_id)


def _recent_outputs(session: dict, stage: str | None = None) -> list:
    return [o for o in session.get("outputs",[]) if stage is None or o.get("stage")==stage]


def _shots(session: dict) -> list:
    if session.get("shots"):return session["shots"]
    shots=[]
    for output in session.get("outputs",[]):
        if output.get("stage")=="shotlist" and output.get("kind")=="text" and output.get("content"):
            try:
                data=json.loads(output["content"])
                if isinstance(data,list):return data
                if isinstance(data,dict) and isinstance(data.get("shots"),list):return data["shots"]
            except ValueError:pass
    return shots


def prompt_pack(session: dict, stage_id: str, shot_id: str = "", app: str | None = None) -> dict:
    stage=_stage(session,stage_id);app=app or session.get("app","chatgpt");profile=APP_PROFILES.get(app,APP_PROFILES["other"]);shots=_shots(session)
    shot=None
    if shot_id:
        matches=[s for s in shots if str(s.get("id",s.get("shot_id","")))==shot_id or str(s.get("shot_number",""))==shot_id]
        if shots and len(matches)!=1:raise ValueError("Unknown or ambiguous shot: " + shot_id)
        shot=matches[0] if len(matches)==1 else {"id":shot_id}
    context = {
        "goal":session.get("goal") or session.get("prompt"),
        "prompt":session.get("prompt"),
        "style":session.get("style"),
        "duration_seconds":session.get("duration_seconds"),
        "aspect_ratio":session.get("aspect_ratio"),
        "output_type":session.get("output_type"),
        "approved_outputs":[{k:o.get(k) for k in ("stage","shot","kind","content","source_url","path") if o.get(k)} for o in session.get("outputs",[]) if o.get("approved")],
        "recent_stage_outputs":_recent_outputs(session,stage_id)[-3:],
        "shotlist":shots,
    }
    per_shot = stage_id in ("storyboard","shotlist","mockups","production","render","review","revision")
    requirements = [
        "Return practical, specific, copy-ready output—not vague advice.",
        "Preserve stable shot IDs + which shots remain unchanged.",
        "Invent original content where allowed; disclose approximations + unsupported features + assumptions.",
        "Separate facts/sources from fiction; flag claims/rights/consent + fact-check status.",
        "Give exact per-shot prompts + settings where relevant.",
    ]
    prompt = "\n".join([
        f"# {stage['title']}",
        stage["purpose"],
        "",
        "## Production context",
        json.dumps(context,indent=2,ensure_ascii=False),
        "",
        *(["## Shot", json.dumps(shot,indent=2,ensure_ascii=False),""] if shot else []),
        "## Required output",
        stage["output"],
        "",
        "## Instructions",
        *("\n- "+x for x in requirements),
        "",
        "## Guardrails",
        *("\n- "+x for x in GUARDRAILS),
        "",
        "## External app",
        profile["setup"],
    ])
    return {
        "stage":stage_id,
        "title":stage["title"],
        "app":app,
        "app_name":profile["name"],
        "setup":profile["setup"],
        "handoff":profile["handoff"],
        "prompt":_secret_safe_text(prompt),
        "copy_prompt":_secret_safe_text(prompt),
        "output_contract":stage["output"],
        "shot":shot,
        "per_shot":per_shot,
        "limitations":profile.get("note",""),
    }


def shot_prompts(session: dict, app: str | None = None) -> list:
    app=app or session.get("app","google-flow");shots=_shots(session);output=[]
    if not shots:
        return [{"status":"needs_shotlist","message":"No shotlist yet. First run shotlist; agent can invent shots once concept/duration/style are known.","prompt":prompt_pack(session,"shotlist",app=app)["prompt"]}]
    for index,shot in enumerate(shots,1):
        shot_id=str(shot.get("id") or shot.get("shot_id") or f"shot-{index:02d}")
        pack=prompt_pack(session,"production",shot_id,app=app)
        pack["stage_title"]=pack.get("title");pack["title"]=shot.get("title") or shot.get("on_screen") or shot.get("purpose") or shot_id
        pack["shot_detail"]=pack.get("shot");pack["shot"]=shot_id
        output.append({"shot_number":index,**pack})
    return output


def handle_message(session_path: Path, message: str, provider=None, stage: str | None = None, app: str | None = None) -> dict:
    _secret_safe_text(message)
    if not message.strip():raise ValueError("message required")
    session_path=session_file(session_path);session=_read(session_path);stage_id=stage or session.get("current_stage","intent");_stage(session,stage_id)
    session["conversation"].append({"role":"user","created":_now(),"content":message})
    pack=prompt_pack(session,stage_id,app=app or session.get("app"))
    source="local-guide"
    if provider:
        response=provider.generate({
            "task":"assisted_production_conversation",
            "message":message,
            "stage":stage_id,
            "context":session,
            "prompt_pack":pack,
            "output_schema":{"message":"string","prompt":"optional copy-ready prompt","next_stage":"optional stage id","revision_requests":"optional list"},
        })
        if not isinstance(response,dict) or not isinstance(response.get("message"),str):raise ValueError("Provider must return message")
        _clean(response);reply=response["message"];source=type(provider).__name__
        if response.get("prompt"):pack["prompt"]=pack["copy_prompt"]=_secret_safe_text(response["prompt"])
        next_stage=response.get("next_stage") or stage_id
        if next_stage not in {s["id"] for s in session["stages"]}:raise ValueError("Provider returned unknown stage")
    else:
        reply = (
            f"**{_stage(session,stage_id)['title']}**\n\n"
            f"Use the prompt below in **{APP_PROFILES.get(app or session.get('app','chatgpt'),APP_PROFILES['other'])['name']}**. "
            "Paste only licensed references; don’t paste secrets. When output returns, add it with source, model/app, settings, rights/consent, and what needs revision.\n\n"
            "Accepted shots stay unchanged; revise only named issues into fresh outputs."
        )
        next_stage=stage_id
    session["conversation"].append({"role":"assistant","created":_now(),"content":reply,"stage":stage_id,"source":source,"prompt":pack["prompt"]})
    session["current_stage"]=next_stage;session["last_prompt"]=pack;session["updated"]=_now();session["history"].append({"created":_now(),"kind":"message","stage":stage_id,"message":message})
    _write_atomic(session_path,_clean(session))
    return {"message":reply,"prompt":pack,"suggested_prompt":pack["prompt"],"stage":stage_id,"next_stage":next_stage,"source":source,"session":session}


def _sha256(path: Path)->str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def _media_probe(path: Path)->dict:
    ffprobe=shutil.which("ffprobe")
    if not ffprobe:return {"status":"unavailable","note":"ffprobe not installed"}
    try:
        raw=subprocess.check_output([ffprobe,"-v","error","-show_entries","format=duration:stream=codec_type,codec_name,width,height,duration","-of","json",str(path)],text=True,timeout=30,stderr=subprocess.DEVNULL)
        data=json.loads(raw);streams=data.get("streams",[])
        return {
            "status":"checked","duration":(data.get("format") or{}).get("duration"),"streams":streams,
            "has_video":any(s.get("codec_type")=="video" for s in streams),"has_audio":any(s.get("codec_type")=="audio" for s in streams),
        }
    except (OSError,ValueError,subprocess.SubprocessError) as exc:return {"status":"failed","error":type(exc).__name__}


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
) -> dict:
    _secret_safe_text(content);_secret_safe_text(source_url);_secret_safe_text(source);_secret_safe_text(notes);_secret_safe_text(provider);_secret_safe_text(model)
    if kind not in ("text","image","video","audio","transcript","file","prompt","url"):raise ValueError("Unsupported output kind")
    session_file_path=session_file(session_path);session=_read(session_file_path);_stage(session,stage)
    if rights not in ("pending","original","licensed","public-domain","generated-provider-terms","approved","not-required","unknown"):raise ValueError("Unsupported rights status")
    output = {
        "id":uuid.uuid4().hex,"created":_now(),"stage":stage,"shot":shot or None,"kind":kind,
        "content":content or None,"path":path or None,"source_url":source_url or None,"provider":provider or session.get("app"),"model":model or None,
        "rights":rights,"consent":consent,"source":source or None,"notes":notes or None,"approved":False,"visual_approval":"pending","factual_verification":"not_checked","renderer":"external-ai","blender_used":False,
    }
    artifact=None
    if path:
        local=Path(path).expanduser().resolve()
        if not local.is_file():raise ValueError("Output file does not exist: " + str(local))
        artifact = {"path":str(local),"sha256":_sha256(local),"bytes":local.stat().st_size,"kind":kind,"stage":stage,"shot":shot or None}
        if kind in ("video","audio","image"):artifact["probe"]=_media_probe(local)
        output["path"]=str(local);output["sha256"]=artifact["sha256"];output["bytes"]=artifact["bytes"]
        output["probe"]=artifact.get("probe")
        output["artifact_verification"]="checksum" + (" + ffprobe" if artifact.get("probe",{}).get("status")=="checked" else "")
        session["artifacts"].append(artifact)
    if source_url:
        if not source_url.startswith(("https://","http://")):raise ValueError("source_url must be http(s)")
        output["artifact_verification"]="url recorded; content + rights not independently verified"
    if content:output["artifact_verification"]="content recorded; factual + visual verification pending"
    session["outputs"].append(output);_stage(session,stage)["outputs"].append(output["id"]);_stage(session,stage)["status"]="output_added"
    provenance={"output_id":output["id"],"stage":stage,"shot":shot or None,"provider":output["provider"],"model":model or None,"source":source or source_url or path or None,"rights":rights,"consent":consent,"created":_now()}
    session["provenance"].append(provenance);session["updated"]=_now();session["history"].append({"created":_now(),"kind":"output","stage":stage,"output_id":output["id"]})
    _write_atomic(session_file_path,_clean(session));return output


def revise(session_path: Path, message: str, stage: str = "review", shot: str = "") -> dict:
    _secret_safe_text(message);session_file_path=session_file(session_path);session=_read(session_file_path);_stage(session,stage)
    revision={"id":uuid.uuid4().hex,"created":_now(),"stage":stage,"shot":shot or None,"request":message,"scope":"targeted; preserve accepted outputs + stable shot ids; render fresh; preserve baseline","status":"requested"}
    session["revision_requests"].append(revision);session["current_stage"]="revision";session["approvals"]["visual"]=False;session["approvals"]["audio"]=False;session["approvals"]["render"]=False;session["approvals"]["release"]=False
    session["history"].append({"created":_now(),"kind":"revision","revision_id":revision["id"],"message":message});_write_atomic(session_file_path,_clean(session))
    return {"revision":revision,"prompt":prompt_pack(session,"revision",shot,session.get("app"))["prompt"]}


def approve(session_path: Path, research=False,factual=False,rights=False,voice_consent=False,visual=False,audio=False,render=False,captions=False,release=False, shot: str = "") -> dict:
    session_file_path=session_file(session_path);session=_read(session_file_path)
    updates={"research":research,"factual":factual,"rights":rights,"voice_consent":voice_consent,"visual":visual,"audio":audio,"render":render,"captions":captions,"release":release}
    for key,value in updates.items():
        if value:session["approvals"][key]=True
    if research:session["research"]["status"]="approved"
    if rights:session["rights"]["status"]="approved"
    if voice_consent:session["rights"]["voice_consent"]="approved"
    session["history"].append({"created":_now(),"kind":"approval","approvals":[k for k,v in updates.items() if v],"shot":shot or None,"note":"Explicit human approval recorded; does not independently verify truth, rights, audio, or visuals."})
    session["updated"]=_now();_write_atomic(session_file_path,_clean(session));return evaluate(session_path)


def evaluate(session_path: Path) -> dict:
    session=_read(session_file(session_path));outputs=session.get("outputs",[]);approvals=session.get("approvals",{})
    required_stages=["research","script","storyboard","shotlist","audio","production","render","review"]
    stage_outputs={stage:any(o.get("stage")==stage for o in outputs) for stage in required_stages}
    stage_outputs["production"]=stage_outputs["production"] or any(o.get("stage")=="production" and o.get("kind") in ("video","image","url","file") for o in outputs)
    stage_outputs["render"]=stage_outputs["render"] or any(o.get("stage")=="render" and o.get("kind") in ("video","url","file") for o in outputs)
    required_approvals=["research","factual","rights","visual","audio","render","captions","release"]
    checks={f"stage_output:{k}":v for k,v in stage_outputs.items()};checks.update({f"approval:{k}":bool(approvals.get(k)) for k in required_approvals})
    blockers=[name for name,passed in checks.items() if not passed]
    return {"mode":"assisted-ai","renderer":"external-ai","blender_used":False,"checks":checks,"blockers":blockers,"ready_to_publish":not blockers,"visual_approval":"approved" if approvals.get("visual") else "pending","factual_approval":"approved" if approvals.get("factual") else "pending","rights_approval":"approved" if approvals.get("rights") else "pending","notes":["Checks track recorded outputs + explicit human approvals; they don’t independently verify facts, rights, generated quality, audio sync, or visual correctness.","No Blender output is claimed."],"session":session}


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest="action",required=True)
    p=sub.add_parser("new");p.add_argument("session",type=Path);p.add_argument("--prompt",required=True);p.add_argument("--app",choices=sorted(APP_PROFILES),default="chatgpt");p.add_argument("--style",default="");p.add_argument("--duration",type=int,default=30);p.add_argument("--aspect",default="9:16");p.add_argument("--output-type",default="video")
    p=sub.add_parser("chat");p.add_argument("session",type=Path);p.add_argument("message");p.add_argument("--stage");p.add_argument("--app",choices=sorted(APP_PROFILES));p.add_argument("--provider");p.add_argument("--model");p.add_argument("--base-url")
    p=sub.add_parser("prompt");p.add_argument("session",type=Path);p.add_argument("stage");p.add_argument("--shot",default="");p.add_argument("--app",choices=sorted(APP_PROFILES))
    p=sub.add_parser("shots");p.add_argument("session",type=Path);p.add_argument("--app",choices=sorted(APP_PROFILES))
    p=sub.add_parser("add-output");p.add_argument("session",type=Path);p.add_argument("stage");p.add_argument("--kind",default="text");p.add_argument("--content",default="");p.add_argument("--path",default="");p.add_argument("--source-url",default="");p.add_argument("--shot",default="");p.add_argument("--provider",default="");p.add_argument("--model",default="");p.add_argument("--rights",default="pending");p.add_argument("--consent",default="pending");p.add_argument("--source",default="");p.add_argument("--notes",default="")
    p=sub.add_parser("revise");p.add_argument("session",type=Path);p.add_argument("message");p.add_argument("--stage",default="review");p.add_argument("--shot",default="")
    p=sub.add_parser("approve");p.add_argument("session",type=Path);p.add_argument("--research",action="store_true");p.add_argument("--factual",action="store_true");p.add_argument("--rights",action="store_true");p.add_argument("--voice-consent",action="store_true");p.add_argument("--visual",action="store_true");p.add_argument("--audio",action="store_true");p.add_argument("--render",action="store_true");p.add_argument("--captions",action="store_true");p.add_argument("--release",action="store_true")
    p=sub.add_parser("show");p.add_argument("session",type=Path);p.add_argument("--evaluate",action="store_true")
    args=parser.parse_args()
    if args.action=="new":result={"session":str(new_session(args.prompt,args.session,args.app,args.style,args.duration,args.aspect,args.output_type))}
    elif args.action=="chat":
        provider=None
        if args.provider:
            if not args.model:raise ValueError("--model required")
            from .providers import create_provider
            provider=create_provider(args.provider,args.model,args.base_url)
        result=handle_message(args.session,args.message,provider=provider,stage=args.stage,app=args.app);result.pop("session",None)
    elif args.action=="prompt":result=prompt_pack(load_session(args.session),args.stage,args.shot,args.app)
    elif args.action=="shots":result=shot_prompts(load_session(args.session),args.app)
    elif args.action=="add-output":result=add_output(args.session,args.stage,args.kind,args.content,args.path,args.source_url,args.shot,args.provider,args.model,args.rights,args.consent,args.source,args.notes)
    elif args.action=="revise":result=revise(args.session,args.message,args.stage,args.shot)
    elif args.action=="approve":result=approve(args.session,args.research,args.factual,args.rights,args.voice_consent,args.visual,args.audio,args.render,args.captions,args.release)
    elif args.action=="show":result=evaluate(args.session) if args.evaluate else load_session(args.session)
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=="__main__":main()
