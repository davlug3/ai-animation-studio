"""Audio import, normalization and mixing helpers for finished reels."""
from __future__ import annotations
import shutil
import subprocess
from pathlib import Path

SAMPLE_RATE = 48000
CHANNELS = 2


def _ffmpeg(ffmpeg="ffmpeg"):
    return ffmpeg or shutil.which("ffmpeg") or "ffmpeg"


def _run(ffmpeg, args):
    subprocess.run([_ffmpeg(ffmpeg), "-v", "error", "-nostdin", "-y", *map(str, args)], check=True)


def normalize(source, dest, ffmpeg="ffmpeg"):
    """Decode any supported input to a consistent PCM WAV format."""
    source = Path(source)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _run(ffmpeg, ["-i", source, "-ar", SAMPLE_RATE, "-ac", CHANNELS, "-c:a", "pcm_s16le", dest])
    return dest


def mix(clips, duration, dest, ffmpeg="ffmpeg", music=None, music_gain=0.12):
    """Mix timed voice clips and optional looping music into one WAV file."""
    clips = list(clips or [])
    duration = max(0.1, float(duration))
    args = ["-filter_complex_threads", "1"]
    filters = []
    labels = []
    for index, clip in enumerate(clips):
        path = Path(clip["path"])
        start = max(0.0, float(clip.get("start", 0.0)))
        gain = max(0.0, float(clip.get("gain", 1.0)))
        args += ["-i", path]
        filters.append(
            f"[{index}:a]aresample={SAMPLE_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={gain},adelay={round(start * 1000)}:all=1,apad,atrim=duration={duration:.9f}[a{index}]"
        )
        labels.append(f"[a{index}]")
    if music:
        index = len(clips)
        args += ["-stream_loop", "-1", "-i", str(music)]
        filters.append(
            f"[{index}:a]aresample={SAMPLE_RATE},aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={max(0.0, float(music_gain))},atrim=duration={duration:.9f}[music]"
        )
        labels.append("[music]")
    if not labels:
        return None
    if len(labels) == 1:
        filters.append(f"{labels[0]}alimiter=limit=0.95,atrim=duration={duration:.9f}[audio]")
    else:
        filters.append(
            "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,"
            f"alimiter=limit=0.95,atrim=duration={duration:.9f}[audio]"
        )
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _run(ffmpeg, args + ["-filter_complex", ";".join(filters), "-map", "[audio]", "-ar", SAMPLE_RATE,
                      "-ac", CHANNELS, "-c:a", "pcm_s16le", dest])
    return dest


def mux(video, audio, dest, ffmpeg="ffmpeg"):
    """Attach an audio track to a video without re-encoding the picture."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _run(ffmpeg, ["-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
                  "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                  "-movflags", "+faststart", dest])
    return dest


def build_audio(script, audio_dir, ffmpeg="ffmpeg", voiceover=None, music=None,
                tts_provider=None, tts_model=None, tts_base_url=None, tts_voice=None,
                tts_command=None, music_gain=0.12):
    """Create a mixed audio track from recorded voiceover, TTS or music.

    Returns a manifest describing the generated files, or None when no audio
    source was supplied. The caller decides whether missing audio is a gate.
    """
    from .tts import synthesize

    audio_dir = Path(audio_dir)
    clips = []
    sources = []
    if voiceover:
        path = normalize(voiceover, audio_dir / "voiceover.wav", ffmpeg=ffmpeg)
        clips.append({"path": str(path), "start": 0.0, "gain": 1.0})
        sources.append({"kind": "voiceover", "path": str(path)})
    elif tts_provider:
        cursor = 0.0
        for beat in script.get("beats", []):
            beat_id = beat.get("id", "beat")
            raw = audio_dir / f"tts_{beat_id}.wav"
            synthesize(tts_provider, beat.get("vo", ""), raw, model=tts_model,
                       base_url=tts_base_url, voice=tts_voice, command=tts_command)
            path = normalize(raw, audio_dir / f"vo_{beat_id}.wav", ffmpeg=ffmpeg)
            clips.append({"path": str(path), "start": cursor, "gain": 1.0})
            sources.append({"kind": "tts", "path": str(path), "beat": beat_id})
            cursor += float(beat.get("seconds", 0.0))
    music_path = None
    if music:
        music_path = normalize(music, audio_dir / "music.wav", ffmpeg=ffmpeg)
        sources.append({"kind": "music", "path": str(music_path), "gain": music_gain})
    if not clips and not music_path:
        return None
    mix_path = mix(clips, script.get("total_seconds", 0.0), audio_dir / "mix.wav",
                   ffmpeg=ffmpeg, music=music_path, music_gain=music_gain)
    return {"mix": str(mix_path), "sources": sources,
            "music_gain": music_gain if music_path else None}