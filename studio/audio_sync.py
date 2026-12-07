"""Measurable audio/caption synchronization checks; no inferred visual or spoken approval."""
from __future__ import annotations

import json
import re
import shlex
import shutil
import subprocess
from collections import Counter
from pathlib import Path

TIME_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")
TOKEN_RE = re.compile(r"[a-z0-9']+")
TOLERANCE = 0.12


def _timestamp(value: str) -> float:
    match = TIME_RE.fullmatch(value.strip())
    if not match:
        raise ValueError("invalid SRT timestamp")
    hours, minutes, seconds, millis = (int(part) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def parse_srt(path: Path) -> list:
    """Parse ordinary SRT captions into start/end/text records."""
    path = Path(path)
    if not path.is_file():
        return []
    captions = []
    blocks = re.split(r"\n\s*\n", path.read_text(errors="replace").strip())
    for block in blocks:
        if not block.strip():
            continue
        lines = block.strip().splitlines()
        if len(lines) < 3:
            raise ValueError("malformed SRT block")
        timing_index = 1 if lines[0].strip().isdigit() else 0
        if timing_index + 1 > len(lines) - 1:
            raise ValueError("missing SRT timing")
        match = re.match(r"\s*(\S+)\s+-->\s+(\S+)\s*", lines[timing_index])
        if not match:
            raise ValueError("malformed SRT timing")
        start = _timestamp(match.group(1)); end = _timestamp(match.group(2))
        captions.append({"start": start, "end": end, "text": "\n".join(lines[timing_index + 1:]).strip()})
    return captions


def _tokens(text: str) -> list:
    return TOKEN_RE.findall(text.lower().replace("’", "'"))


def _normalized(text: str) -> str:
    return " ".join(_tokens(text))


def _duration(value) -> float | None:
    try:
        number = float(value)
        return number if number >= 0 else None
    except (TypeError, ValueError):
        return None


def probe_media(path: Path, ffprobe: str = "ffprobe") -> dict:
    """Return actual stream/duration facts; absence is explicit, never inferred."""
    result = {"has_video": False, "has_audio": False, "video_duration": None, "audio_duration": None, "error": None}
    if not shutil.which(ffprobe) and not Path(ffprobe).exists():
        result["error"] = "ffprobe unavailable"; return result
    try:
        raw = subprocess.check_output([
            ffprobe, "-v", "error", "-show_entries",
            "stream=codec_type,duration:format=duration", "-of", "json", str(path),
        ], text=True, timeout=30, stderr=subprocess.DEVNULL)
        data = json.loads(raw)
        streams = data.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), None)
        audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
        format_duration = _duration((data.get("format") or {}).get("duration"))
        result.update({
            "has_video": video is not None,
            "has_audio": audio is not None,
            "video_duration": _duration((video or {}).get("duration")) or format_duration,
            "audio_duration": _duration((audio or {}).get("duration")) or format_duration,
        })
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        result["error"] = type(exc).__name__
    return result


def _transcribe(command: str, audio_path: Path, out: Path) -> str:
    """Run an explicitly trusted local transcription argv template; no shell."""
    transcript_path = out / "audio" / "transcript.txt"
    transcript_path.parent.mkdir(parents=True, exist_ok=True)
    replacements = {"input": str(audio_path), "output": str(transcript_path), "prompt": "", "text": ""}
    argv = []
    for token in shlex.split(command):
        value = token
        for key, replacement in replacements.items():
            value = value.replace("{" + key + "}", replacement)
        argv.append(value)
    if not argv:
        raise ValueError("transcription command required")
    subprocess.run(argv, check=True, timeout=300)
    if not transcript_path.is_file():
        raise ValueError("transcription command did not produce output")
    return transcript_path.read_text(errors="replace")


def audio_sync_report(
    out: Path,
    script: dict,
    rendered_duration: float | None = None,
    fps: int = 24,
    shotlist: list | None = None,
    transcription_command: str | None = None,
    ffprobe: str = "ffprobe",
) -> dict:
    """Check caption source matching, contiguous timing, rendered duration, AV streams and optional lexical content.

    Optional transcription verifies lexical recall only. It does not verify
    phoneme, viseme, lip, or acoustic synchronization.
    """
    out = Path(out)
    issues: list = []
    warnings: list = []
    captions_path = out / "captions.srt"
    master = out / "production.mp4"
    captioned = out / "production.captioned.mp4"
    rendered_duration = float(rendered_duration if rendered_duration is not None else script.get("total_seconds", 0.0) or 0.0)
    try:
        captions = parse_srt(captions_path)
    except ValueError as exc:
        captions = []; issues.append("caption parse error: " + str(exc))
    if not captions_path.is_file(): issues.append("captions.srt missing")
    elif not captions: issues.append("no captions parsed")
    previous_end = 0.0
    for index, caption in enumerate(captions, 1):
        if caption["end"] <= caption["start"]:
            issues.append(f"caption {index} has non-positive duration")
        if index == 1:
            if caption["start"] > TOLERANCE: issues.append("caption start is not at 0 / first shot start")
        else:
            delta = caption["start"] - previous_end
            if delta > TOLERANCE: issues.append(f"caption {index} gap before start")
            if delta < -TOLERANCE: issues.append(f"caption {index} overlap before start")
        previous_end = caption["end"]
    caption_duration = captions[-1]["end"] if captions else 0.0
    if captions and caption_duration < rendered_duration - TOLERANCE:
        issues.append("caption ending early / duration mismatch with rendered duration")
    if captions and caption_duration > rendered_duration + TOLERANCE:
        issues.append("caption ending late / duration mismatch with rendered duration")
    first_caption_start = captions[0]["start"] if captions else None
    caption_start_match = first_caption_start is not None and abs(first_caption_start) <= TOLERANCE

    expected_text = " ".join(str(b.get("vo") or b.get("on_screen") or "") for b in script.get("beats", []))
    srt_text = " ".join(c.get("text", "") for c in captions)
    source_caption_match = _normalized(expected_text) == _normalized(srt_text) if expected_text else not srt_text
    if not source_caption_match: warnings.append("SRT text differs from generated shot voiceover source")
    captioned_master_present = captioned.is_file() and captioned.stat().st_size > 0
    if not captioned_master_present: issues.append("production.captioned.mp4 captioned master missing")
    master_present = master.is_file() and master.stat().st_size > 0
    if not master_present: issues.append("production.mp4 master missing")

    probe = probe_media(master, ffprobe=ffprobe) if master_present else {"has_video": False, "has_audio": False}
    if master_present:
        if not probe.get("has_video"): issues.append("rendered master has no video stream")
        if not probe.get("has_audio"): issues.append("rendered master has no audio stream")
        video_duration = probe.get("video_duration")
        audio_duration = probe.get("audio_duration")
        if video_duration is not None and abs(video_duration - rendered_duration) > TOLERANCE:
            issues.append("rendered video duration mismatch")
        if video_duration is not None and audio_duration is not None and abs(audio_duration - video_duration) > TOLERANCE:
            issues.append("audio/video stream duration mismatch")
        if audio_duration is not None and abs(audio_duration - rendered_duration) > TOLERANCE:
            issues.append("rendered audio duration mismatch")
        if probe.get("error"): warnings.append("ffprobe could not measure stream duration; check not verified")
    else:
        video_duration = None; audio_duration = None
    # `has_audio` in QA means mixed source exists; output stream presence is checked separately here.
    mixed_source_present = (out / "audio" / "mix.wav").is_file()
    if not mixed_source_present: issues.append("mixed audio source missing")

    content_sync = {"status": "not_checked_no_transcriber", "lexical_recall": None, "lexical_precision": None}
    content_gate = "not_checked"
    if transcription_command:
        try:
            transcript = _transcribe(transcription_command, master, out)
            expected_tokens = Counter(_tokens(expected_text)); actual_tokens = Counter(_tokens(transcript))
            expected_total = sum(expected_tokens.values()); actual_total = sum(actual_tokens.values())
            matched = sum((expected_tokens & actual_tokens).values())
            recall = matched / expected_total if expected_total else 1.0
            precision = matched / actual_total if actual_total else 0.0
            content_sync = {
                "status": "checked_lexical",
                "lexical_recall": round(recall, 4),
                "lexical_precision": round(precision, 4),
                "expected_words": expected_total,
                "transcribed_words": actual_total,
                "matched_words": matched,
            }
            content_gate = "pass" if recall >= 0.75 and precision >= 0.75 else "fail"
            if content_gate == "fail": issues.append("optional transcription lexical content mismatch")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            content_sync = {"status": "failed", "error": type(exc).__name__, "lexical_recall": None, "lexical_precision": None}
            content_gate = "fail"; issues.append("optional transcription command failed")

    timing_issues = [issue for issue in issues if "lexical" not in issue and "transcription" not in issue]
    return {
        "timing_sync_gate": "pass" if not timing_issues else "fail",
        "audio_sync_gate": "pass" if not timing_issues and mixed_source_present else "fail",
        "content_sync_gate": content_gate,
        "content_sync": content_sync,
        "captioned_master_present": captioned_master_present,
        "source_caption_match": source_caption_match,
        "caption_start_match": caption_start_match,
        "caption_count": len(captions),
        "caption_duration": round(caption_duration, 4),
        "rendered_duration": round(rendered_duration, 4),
        "video_duration": round(video_duration, 4) if video_duration is not None else None,
        "audio_duration": round(audio_duration, 4) if audio_duration is not None else None,
        "duration_delta": round(caption_duration - rendered_duration, 4),
        "video_duration_delta": round(video_duration - rendered_duration, 4) if video_duration is not None else None,
        "audio_duration_delta": round(audio_duration - rendered_duration, 4) if audio_duration is not None else None,
        "mixed_source_present": mixed_source_present,
        "probe": probe,
        "issues": issues,
        "warnings": warnings,
        "limitations": [
            "Checks contiguous caption timing and source matching, rendered/audio duration, output streams, and presence.",
            "Optional transcription checks lexical recall/precision only; it does not verify phoneme or lip synchronization, pronunciation, acoustic timing, or visual approval.",
            "When no transcription command is configured, spoken-word content synchronization is not checked; human listening remains required.",
        ],
    }
