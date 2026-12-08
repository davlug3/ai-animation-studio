"""Standalone immutable asset and editorial contracts."""
from dataclasses import dataclass
from pathlib import PurePosixPath
import re

def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
        raise ValueError("Invalid identifier")
    return value

@dataclass(frozen=True)
class Asset:
    id: str
    version: str
    sha256: str
    path: str
    source: str
    license: str

    def validate(self):
        identifier(self.id)
        identifier(self.version)
        if not re.fullmatch(r"[a-f0-9]{64}", self.sha256):
            raise ValueError("Invalid checksum")
        p = PurePosixPath(self.path)
        if not p.parts or p.is_absolute() or ".." in p.parts or "\\" in self.path or ":" in self.path:
            raise ValueError("Expected relative path")
        if not self.source.strip() or not self.license.strip():
            raise ValueError("Source and license required")
        return self

@dataclass(frozen=True)
class Clip:
    id: str
    asset_id: str
    asset_version: str
    start: int
    source_start: int
    frames: int

@dataclass(frozen=True)
class Track:
    id: str
    kind: str
    clips: tuple[Clip, ...]

@dataclass(frozen=True)
class Timeline:
    fps_num: int
    fps_den: int
    tracks: tuple[Track, ...]
    version: int = 1

    def validate(self, assets):
        if type(self.version) is not int or self.version != 1:
            raise ValueError("Unsupported timeline version")
        if any(type(n) is not int or n <= 0 for n in (self.fps_num, self.fps_den)):
            raise ValueError("Invalid frame rate")
        if self.fps_num > 240 * self.fps_den:
            raise ValueError("Frame rate exceeds limit")
        available = set()
        for asset in assets:
            key = (asset.validate().id, asset.version)
            if key in available:
                raise ValueError("Duplicate asset version")
            available.add(key)
        track_ids, clip_ids = set(), set()
        duration = 0
        for track in self.tracks:
            if identifier(track.id) in track_ids or track.kind not in ("video", "audio"):
                raise ValueError("Invalid or duplicate track")
            track_ids.add(track.id)
            end = 0
            for clip in track.clips:
                if any(type(n) is not int for n in (clip.start, clip.source_start, clip.frames)):
                    raise ValueError("Expected integer frame ranges")
            for clip in sorted(track.clips, key=lambda c: c.start):
                if identifier(clip.id) in clip_ids:
                    raise ValueError("Duplicate clip")
                clip_ids.add(clip.id)
                if (clip.asset_id, clip.asset_version) not in available:
                    raise ValueError("Unknown asset version")
                if clip.start < end or clip.source_start < 0 or clip.frames <= 0:
                    raise ValueError("Invalid or overlapping clip")
                end = clip.start + clip.frames
                duration = max(duration, end)
        return duration
