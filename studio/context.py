"""Project-local persistent context for provider-independent sessions."""
from __future__ import annotations
import json
import time
from pathlib import Path

CONTEXT_VERSION = 1


def default_context(project: dict | None = None) -> dict:
    project = project or {}
    return {
        "version": CONTEXT_VERSION,
        "brief": {
            "goal": "",
            "audience": "",
            "platform": "",
            "tone": "",
        },
        "style_pack": project.get("style_pack", "clean-explainer"),
        "approved_decisions": [],
        "rejected_decisions": [],
        "research_notes": [],
        "claim_status": project.get("research", {}).get("status", "draft"),
        "rights_notes": [],
        "open_questions": [],
        "rolling_summary": "",
        "history": [],
    }


def context_dir(project_path: Path) -> Path:
    return Path(project_path).parent / "context"


def load_project(project_path: Path) -> dict:
    return json.loads(Path(project_path).read_text())


def write_project(project_path: Path, project: dict) -> None:
    project_path = Path(project_path)
    project_path.write_text(json.dumps(project, indent=2) + "\n")


def sync_context(project_path: Path, project: dict) -> dict:
    project_path = Path(project_path)
    ctx = project.setdefault("context", default_context(project))
    ctx.setdefault("version", CONTEXT_VERSION)
    ctx.setdefault("approved_decisions", [])
    ctx.setdefault("rejected_decisions", [])
    ctx.setdefault("research_notes", [])
    ctx.setdefault("rights_notes", [])
    ctx.setdefault("open_questions", [])
    ctx.setdefault("history", [])
    ctx["style_pack"] = project.get("style_pack", ctx.get("style_pack", "clean-explainer"))
    ctx["claim_status"] = project.get("research", {}).get("status", ctx.get("claim_status", "draft"))
    root = context_dir(project_path); root.mkdir(parents=True, exist_ok=True)
    (root / "history").mkdir(exist_ok=True)
    brief = ctx.get("brief", {})
    (root / "brief.md").write_text("\n".join([
        "# Creative brief",
        "",
        f"- Prompt: {project.get('prompt', '')}",
        f"- Goal: {brief.get('goal', '')}",
        f"- Audience: {brief.get('audience', '')}",
        f"- Platform: {brief.get('platform', '')}",
        f"- Tone: {brief.get('tone', '')}",
    ]) + "\n")
    (root / "decisions.jsonl").write_text("".join(json.dumps(x) + "\n" for x in ctx["approved_decisions"] + ctx["rejected_decisions"]))
    (root / "summary.md").write_text((ctx.get("rolling_summary") or project.get("prompt", "")) + "\n")
    (root / "context.json").write_text(json.dumps(ctx, indent=2) + "\n")
    return ctx


def append_decision(project_path: Path, note: str, approved: bool = True, reason: str = "") -> dict:
    project_path = Path(project_path)
    project = load_project(project_path)
    ctx = sync_context(project_path, project)
    item = {"note": note, "reason": reason, "created": time.time(), "approved": approved}
    key = "approved_decisions" if approved else "rejected_decisions"
    ctx[key].append(item)
    ctx["history"].append({"kind": "decision", **item})
    write_project(project_path, project)
    sync_context(project_path, project)
    history_dir = context_dir(project_path) / "history"; history_dir.mkdir(parents=True, exist_ok=True)
    session = history_dir / f"decision-{int(time.time() * 1000)}.json"; session.write_text(json.dumps(item, indent=2) + "\n")
    return item


def context_packet(project_path: Path, max_chars: int = 12000) -> dict:
    project = load_project(project_path)
    ctx = sync_context(project_path, project)
    packet = {
        "prompt": project.get("prompt", ""),
        "classification": project.get("classification", {}),
        "style_pack": project.get("style_pack", ""),
        "research": project.get("research", {}),
        "rights": project.get("rights", {}),
        "script": project.get("script", {}),
        "storyboard": project.get("storyboard", []),
        "shotlist": project.get("shotlist", []),
        "audio_plan": project.get("audio_plan", {}),
        "context": ctx,
    }
    encoded = json.dumps(packet)
    if len(encoded) > max_chars:
        packet["truncated"] = True
    return packet