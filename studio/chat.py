"""Provider-neutral project chat proposals; nothing is applied without approval."""
from __future__ import annotations
import copy
import difflib
import json
from pathlib import Path

from .context import append_decision, context_packet, load_project, write_project

ALLOWED_EDITS = {
    "script_beat": {"on_screen", "vo", "seconds"},
    "classification": {"type", "rationale", "confidence"},
    "style_pack": {"name"},
    "audio_plan": {"tracks"},
    "storyboard": {"panels"},
    "shotlist": {"shots"},
}


def _shorten(text: str, max_len: int = 24) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len - 1].rstrip() + "…"


def _deterministic_request(request: str) -> dict:
    lower = request.lower()
    edits = []
    if any(word in lower for word in ("shorter", "shorten", "safe area", "overflow", "tighten")):
        edits.append({"kind": "script_beat", "id": "p3", "changes": {"on_screen": "Use a CTA"}})
    if "fiction" in lower:
        edits.append({"kind": "classification", "id": "video", "changes": {"type": "fiction", "rationale": request}})
    elif "scientific" in lower:
        edits.append({"kind": "classification", "id": "video", "changes": {"type": "scientific", "rationale": request}})
    elif "artistic" in lower:
        edits.append({"kind": "classification", "id": "video", "changes": {"type": "artistic", "rationale": request}})
    if "editorial" in lower:
        edits.append({"kind": "style_pack", "id": "style", "changes": {"name": "editorial"}})
    elif "cinematic" in lower:
        edits.append({"kind": "style_pack", "id": "style", "changes": {"name": "cinematic"}})
    if not edits:
        edits.append({"kind": "script_beat", "id": "p1", "changes": {"on_screen": _shorten(request, 24)}})
    return {"reason": request, "edits": edits}


def validate_proposal(proposal: dict) -> None:
    if not isinstance(proposal, dict) or set(proposal) != {"reason", "edits"}:
        raise ValueError("Proposal requires reason and edits")
    if not isinstance(proposal["reason"], str) or not proposal["reason"].strip():
        raise ValueError("Proposal reason required")
    if not isinstance(proposal["edits"], list) or not proposal["edits"]:
        raise ValueError("Proposal edits required")
    for edit in proposal["edits"]:
        if not isinstance(edit, dict):
            raise ValueError("Edit must be object")
        kind = edit.get("kind")
        if kind not in ALLOWED_EDITS:
            raise ValueError("Unsupported edit kind: " + str(kind))
        if not isinstance(edit.get("id"), str) or not edit["id"]:
            raise ValueError("Edit id required")
        changes = edit.get("changes")
        if not isinstance(changes, dict) or not changes:
            raise ValueError("Edit changes required")
        if not set(changes) <= ALLOWED_EDITS[kind]:
            raise ValueError("Unsupported fields for " + kind)
        allowed_keys = {"kind", "id", "changes"}
        if not set(edit) <= allowed_keys:
            raise ValueError("Unsupported edit fields")


def apply_proposal(project: dict, proposal: dict) -> dict:
    validate_proposal(proposal)
    revised = copy.deepcopy(project)
    for edit in proposal["edits"]:
        kind = edit["kind"]; ident = edit["id"]; changes = edit["changes"]
        if kind == "script_beat":
            targets = [b for b in revised["script"]["beats"] if b.get("id") == ident]
            if len(targets) != 1:
                raise ValueError("Unknown or ambiguous script beat: " + ident)
            target = targets[0]
        elif kind == "classification":
            target = revised.setdefault("classification", {})
        elif kind == "style_pack":
            name = changes["name"]
            revised["style_pack"] = name
            continue
        elif kind == "audio_plan":
            target = revised.setdefault("audio_plan", {})
        elif kind == "storyboard":
            revised["storyboard"] = changes["panels"]
            continue
        elif kind == "shotlist":
            revised["shotlist"] = changes["shots"]
            continue
        else:
            raise ValueError("Unsupported edit kind")
        if kind == "style_pack":
            continue
        if isinstance(target, dict):
            target.update(changes)
        else:
            raise ValueError("Edit target is not object")
    return revised


def propose_change(project_path: Path, request: str, provider=None) -> dict:
    project_path = Path(project_path)
    project = load_project(project_path)
    if not request.strip():
        raise ValueError("Request required")
    packet = context_packet(project_path)
    if provider is None:
        try:
            from .provider_registry import provider_for_stage
            provider = provider_for_stage(project_path, "chat")
        except Exception:
            provider = None
    if provider:
        proposal = provider.generate({
            "task": "propose_project_changes",
            "request": request,
            "context": packet,
            "output_schema": {"reason": "string", "edits": [{"kind": list(ALLOWED_EDITS), "id": "string", "changes": {}}]},
        })
    else:
        proposal = _deterministic_request(request)
    validate_proposal(proposal)
    revised = apply_proposal(project, proposal)
    before = json.dumps(project, indent=2, sort_keys=True).splitlines()
    after = json.dumps(revised, indent=2, sort_keys=True).splitlines()
    diff = "\n".join(difflib.unified_diff(before, after, fromfile="project.json", tofile="project.json"))
    return {"request": request, "proposal": proposal, "diff": diff, "approved": False}


def apply_chat_proposal(project_path: Path, proposal_path: Path, approve: bool) -> dict:
    if not approve:
        raise ValueError("Explicit approval is required")
    project_path = Path(project_path)
    proposal_path = Path(proposal_path)
    payload = json.loads(proposal_path.read_text())
    proposal = payload.get("proposal", payload)
    project = load_project(project_path)
    revised = apply_proposal(project, proposal)
    write_project(project_path, revised)
    append_decision(project_path, proposal["reason"], approved=True, reason="chat proposal approved")
    return revised