"""Rights, consent and disclosure release manifest.

A render is not publishable because its pixels are valid. This module records the
licensing and consent facts a human is responsible for, and refuses to report a
release gate as passing when those facts are missing or unapproved.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1

FINAL_LICENSES = {
    "original",
    "licensed",
    "public-domain",
    "cc0",
    "generated-provider-terms",
    "not-required",
}
FINAL_CONSENTS = {"script-provided", "approved", "not-required"}
APPROVAL_STATES = {"pending", "approved", "not-required"}
SOURCE_REQUIRED_LICENSES = {"licensed", "generated-provider-terms"}
AUDIO_KINDS = {"voiceover", "tts", "music", "ambience", "foley"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def new_release(
    title: str,
    *,
    assets: list | tuple = (),
    audio: list | tuple = (),
    fonts: list | tuple = (),
    third_party: list | tuple = (),
    ai_disclosure=None,
    disclosure_text: str = "",
    reviewer: str = "",
    rights_approval: str = "pending",
    voice_consent_approval: str = "pending",
    music_approval: str = "pending",
    notes: list | tuple = (),
    outputs: list | tuple = (),
) -> dict:
    """Build a manifest. Nothing is approved unless a human says so."""
    for name, value in (
        ("rights_approval", rights_approval),
        ("voice_consent_approval", voice_consent_approval),
        ("music_approval", music_approval),
    ):
        if value not in APPROVAL_STATES:
            raise ValueError(f"Unsupported {name}: {value}")
    return {
        "schema_version": SCHEMA_VERSION,
        "created_at": _now(),
        "work": {
            "title": _text(title),
            "ai_disclosure": ai_disclosure,
            "disclosure_text": _text(disclosure_text),
        },
        "assets": [dict(item) for item in assets],
        "audio": [dict(item) for item in audio],
        "fonts": [dict(item) for item in fonts],
        "third_party": [dict(item) for item in third_party],
        "approvals": {
            "rights": rights_approval,
            "voice_consent": voice_consent_approval,
            "music": music_approval,
        },
        "reviewer": _text(reviewer),
        "reviewed_at": _now() if reviewer else None,
        "outputs": [dict(item) for item in outputs],
        "notes": [str(item) for item in notes],
    }


def record_outputs(release: dict, paths, root: Path | None = None) -> dict:
    """Checksum existing output files; missing files are a gate blocker."""
    root = Path(root) if root else None
    entries = []
    for path in paths:
        path = Path(path)
        relative = path.relative_to(root).as_posix() if root and path.is_relative_to(root) else path.name
        entry = {"path": relative, "sha256": None, "bytes": None}
        if path.is_file():
            entry["sha256"] = sha256(path)
            entry["bytes"] = path.stat().st_size
        entries.append(entry)
    release["outputs"] = entries
    return release


def evaluate_release(release: dict) -> dict:
    """Return the publish gate and explicit blockers. Never infers approval."""
    blockers: list[dict] = []
    checks: dict[str, bool] = {}

    if not isinstance(release, dict) or release.get("schema_version") != SCHEMA_VERSION:
        return {
            "release_gate": "fail",
            "checks": {"schema": False},
            "blockers": [{"code": "schema", "message": "Missing or unsupported release manifest"}],
        }

    work = release.get("work") or {}
    disclosure = work.get("ai_disclosure")
    checks["disclosure_declared"] = isinstance(disclosure, bool)
    if not isinstance(disclosure, bool):
        blockers.append({"code": "disclosure", "message": "AI disclosure (true/false) is not declared"})
    elif disclosure and not _text(work.get("disclosure_text")):
        checks["disclosure_text"] = False
        blockers.append({"code": "disclosure_text", "message": "AI disclosure is enabled but no disclosure text is recorded"})
    else:
        checks["disclosure_text"] = True

    assets = release.get("assets") or []
    bad_assets = []
    for asset in assets:
        license_value = asset.get("license")
        source = _text(asset.get("source"))
        if license_value not in FINAL_LICENSES:
            bad_assets.append(f"{asset.get('id', '?')}: license={license_value}")
        elif license_value in SOURCE_REQUIRED_LICENSES and not source:
            bad_assets.append(f"{asset.get('id', '?')}: missing source for {license_value}")
    checks["assets"] = not bad_assets
    for problem in bad_assets:
        blockers.append({"code": "asset_rights", "message": problem})

    audio = release.get("audio") or []
    bad_audio = []
    for track in audio:
        kind = track.get("kind")
        if kind not in AUDIO_KINDS:
            bad_audio.append(f"{track.get('id', '?')}: unsupported kind={kind}")
            continue
        if track.get("license") not in FINAL_LICENSES:
            bad_audio.append(f"{track.get('id', '?')}: license={track.get('license')}")
        if track.get("consent") not in FINAL_CONSENTS:
            bad_audio.append(f"{track.get('id', '?')}: consent={track.get('consent')}")
        if track.get("license") in SOURCE_REQUIRED_LICENSES and not _text(track.get("source")):
            bad_audio.append(f"{track.get('id', '?')}: missing source for {track.get('license')}")
    if any(t.get("kind") in ("voiceover", "tts") for t in audio):
        approvals = release.get("approvals") or {}
        if approvals.get("voice_consent") not in ("approved", "not-required"):
            bad_audio.append("voice use requires approved voice consent")
    if any(t.get("kind") == "music" for t in audio):
        approvals = release.get("approvals") or {}
        if approvals.get("music") not in ("approved", "not-required"):
            bad_audio.append("music use requires approved music rights")
        checks["music"] = True
    checks["audio"] = not bad_audio
    for problem in bad_audio:
        blockers.append({"code": "audio_rights", "message": problem})

    bad_third_party = []
    for item in release.get("third_party") or []:
        if not _text(item.get("name")):
            bad_third_party.append("third-party entry without a name")
        if item.get("license") not in FINAL_LICENSES:
            bad_third_party.append(f"{item.get('name', '?')}: license={item.get('license')}")
        if not _text(item.get("source")):
            bad_third_party.append(f"{item.get('name', '?')}: missing source")
    checks["third_party"] = not bad_third_party
    for problem in bad_third_party:
        blockers.append({"code": "third_party", "message": problem})

    approvals = release.get("approvals") or {}
    rights_approved = approvals.get("rights") == "approved"
    checks["rights_approved"] = rights_approved
    if not rights_approved:
        blockers.append({"code": "rights_approval", "message": "Rights have not been approved by a human"})

    reviewer = _text(release.get("reviewer"))
    checks["reviewer"] = bool(reviewer)
    if rights_approved and not reviewer:
        blockers.append({"code": "reviewer", "message": "Rights approval requires a named reviewer"})

    outputs = release.get("outputs") or []
    bad_outputs = [
        str(entry.get("path", "?"))
        for entry in outputs
        if not entry.get("sha256") or len(str(entry.get("sha256"))) != 64
    ]
    checks["outputs"] = bool(outputs) and not bad_outputs
    if not outputs:
        blockers.append({"code": "outputs", "message": "No checksummed outputs recorded"})
    for name in bad_outputs:
        blockers.append({"code": "output", "message": f"output missing or unchecksummed: {name}"})

    return {
        "release_gate": "pass" if not blockers else "fail",
        "checks": checks,
        "blockers": blockers,
        "approvals": approvals,
        "reviewer": reviewer or None,
        "notes": [
            "Release gate checks recorded rights metadata and explicit human approval only.",
            "It cannot verify ownership, consent, facts, quality, captions or visuals.",
        ],
    }


def write_release(path: Path, release: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(release, indent=2) + "\n")
    temporary.replace(path)
    return path
