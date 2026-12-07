"""Manual/assisted video generation provider adapters.

These adapters record provenance for external video generation steps.
They do not auto-drive ToS-risky services. The default mode is manual.
"""
from __future__ import annotations
import json
import time
from pathlib import Path


class ManualVideoProvider:
    """Record a manual video generation step with full provenance."""

    def __init__(self, name: str = "manual"):
        self.name = name

    def generate_clip(self, prompt: str, output: Path, settings: dict | None = None) -> dict:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        manifest = {
            "provider": self.name,
            "mode": "manual",
            "prompt": prompt,
            "settings": settings or {},
            "created_at": time.time(),
            "output": str(output),
            "note": "Manual step: a human must generate the clip externally and place it at the output path.",
        }
        manifest_path = output.with_suffix(".provider.json")
        manifest_path.write_text(json.dumps(manifest, indent=2))
        return manifest


class FlowProvider(ManualVideoProvider):
    """Google Flow manual adapter. Does not auto-drive."""

    def __init__(self):
        super().__init__("google-flow")


class RunwayProvider(ManualVideoProvider):
    """Runway manual adapter. Does not auto-drive."""

    def __init__(self):
        super().__init__("runway")


def create_video_provider(kind: str):
    if kind in ("manual", "none"):
        return ManualVideoProvider()
    if kind in ("flow", "google-flow"):
        return FlowProvider()
    if kind == "runway":
        return RunwayProvider()
    raise ValueError("Unsupported video provider: " + kind)