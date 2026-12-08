"""Shared artifact hashing, probing and session copy helpers."""
import hashlib
import json
import re
import shutil
import subprocess
import uuid
from pathlib import Path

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


