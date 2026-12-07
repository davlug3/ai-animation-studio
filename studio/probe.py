"""Record what the current runtime can actually do.

Capability status in ``studio.capabilities`` describes the authored contract; this
probe records the host, Blender build and media toolchain actually available so
claims distinguish schema support from native-verified execution.
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from .blender_runtime import command

SCHEMA_VERSION = 1
REQUIRED_FFMPEG_FILTERS = ("subtitles", "aresample", "amix", "afade")
REQUIRED_FFMPEG_ENCODERS = ("libx264", "aac")
CAPTION_FONTS = (
    "/system/fonts/DroidSans.ttf",
    "/system/fonts/Roboto-Regular.ttf",
)


def _run(argv, timeout=120):
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": result.returncode == 0, "code": result.returncode,
            "stdout": result.stdout, "stderr": result.stderr}


def _first_line(text):
    return (text or "").strip().splitlines()[0] if (text or "").strip() else ""


def host_probe():
    usage = shutil.disk_usage(Path.cwd())
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "cpu_count": __import__("os").cpu_count(),
        "disk_free_bytes": usage.free,
        "disk_total_bytes": usage.total,
    }


def ffmpeg_probe(ffmpeg="ffmpeg", ffprobe="ffprobe"):
    version = _run([ffmpeg, "-version"])
    filters = _run([ffmpeg, "-hide_banner", "-filters"])
    encoders = _run([ffmpeg, "-hide_banner", "-encoders"])
    filter_text = filters.get("stdout", "")
    encoder_text = encoders.get("stdout", "")
    present_filters = {name: bool(re.search(rf"\s{re.escape(name)}\s", filter_text))
                       for name in REQUIRED_FFMPEG_FILTERS}
    present_encoders = {name: bool(re.search(rf"\s{re.escape(name)}\s", encoder_text))
                        for name in REQUIRED_FFMPEG_ENCODERS}
    probe_version = _run([ffprobe, "-version"])
    return {
        "version": _first_line(version.get("stdout")),
        "ffprobe_version": _first_line(probe_version.get("stdout")),
        "filters": present_filters,
        "encoders": present_encoders,
        "usable": version.get("ok", False) and all(present_filters.values()) and all(present_encoders.values()),
    }


def fonts_probe():
    import os
    found = [path for path in CAPTION_FONTS if os.path.isfile(path)]
    match = _run(["fc-match", "sans"])
    return {
        "caption_font": found[0] if found else None,
        "found": found,
        "fontconfig_match": _first_line(match.get("stdout")),
        "usable": bool(found),
    }


def blender_probe(blender="blender", root: Path | None = None, destination: Path | None = None):
    root = Path(root or Path.cwd()).resolve()
    destination = Path(destination or (root / "blender-probe.json")).resolve()
    script = Path(__file__).with_name("blender_probe.py").resolve()
    args = ["-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
            "--python", str(script), "--", str(destination)]
    result = _run(command(blender, args, [root, destination.parent]), timeout=300)
    if not result.get("ok") or not destination.is_file():
        return {"available": False,
                "error": (result.get("stderr") or result.get("error") or "blender probe failed").strip()[-2000:]}
    data = json.loads(destination.read_text())
    data["available"] = True
    return data


def capability_verification(blender: dict) -> dict:
    """Map probed evidence onto capability status without overstating verification."""
    solvers = blender.get("solvers", {})
    build = blender.get("build_options", {})
    devices = blender.get("cycles_devices", {})
    gpu = devices.get("gpu_devices") or []
    return {
        "render.cycles": {
            "status": "supported",
            "native_verified": bool(blender.get("available")),
            "devices": ["CPU"] + [d["type"] for d in gpu],
            "note": "GPU execution requires an enumerated device; never assume CUDA/OPTIX.",
        },
        "physics.rigid_body": {"status": "supported" if solvers.get("rigid_body") else "unavailable"},
        "physics.cloth": {"status": "supported" if solvers.get("cloth_modifier") else "unavailable"},
        "physics.soft_body": {"status": "supported" if solvers.get("soft_body_modifier") else "unavailable"},
        "physics.fluid": {
            "status": "experimental",
            "native_verified": False,
            "openvdb": bool(build.get("openvdb")),
            "note": "Mantaflow liquid is experimental until a native bake and render succeed on this runtime; gas domains require OpenVDB.",
        },
    }


def collect(blender="blender", root: Path | None = None, workdir: Path | None = None,
            probe_blender=True, ffmpeg="ffmpeg", ffprobe="ffprobe",
            expect_blender: str = "", expect_ffmpeg: str = "") -> dict:
    root = Path(root or Path.cwd()).resolve()
    workdir = Path(workdir or (root / "runtime-probe")).resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    blender_data = (blender_probe(blender, root, workdir / "blender-probe.json")
                    if probe_blender else {"available": False, "error": "skipped"})
    media = ffmpeg_probe(ffmpeg, ffprobe)
    fonts = fonts_probe()
    host = host_probe()
    warnings = []
    if not blender_data.get("available"):
        warnings.append("Blender unavailable: " + str(blender_data.get("error", ""))[:200])
    if not media.get("usable"):
        warnings.append("ffmpeg/ffprobe missing required filters or encoders")
    if not fonts.get("usable"):
        warnings.append("no caption font found at known system paths")
    if host["disk_free_bytes"] < 2 * 1024**3:
        warnings.append("less than 2 GiB free disk space")
    gpu = blender_data.get("cycles_devices", {}).get("gpu_devices") or []
    if blender_data.get("available") and not gpu:
        warnings.append("no GPU device enumerated; CPU rendering only")
    version = str(blender_data.get("version", ""))
    if expect_blender and version and not version.startswith(expect_blender):
        warnings.append(f"Blender {version} differs from recorded baseline {expect_blender}")
    ffmpeg_version = media.get("version", "")
    if expect_ffmpeg and ffmpeg_version and expect_ffmpeg not in ffmpeg_version:
        warnings.append(f"ffmpeg {ffmpeg_version} differs from recorded baseline {expect_ffmpeg}")
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "host": host,
        "ffmpeg": media,
        "fonts": fonts,
        "blender": blender_data,
        "capability_verification": capability_verification(blender_data),
        "warnings": warnings,
        "notes": [
            "Probed evidence only; not visual, audio, factual or rights approval.",
            "Schema support in studio.capabilities is separate from native verification.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Record runtime capabilities")
    parser.add_argument("--output", type=Path, default=Path("output/runtime"))
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--expect-blender", default="")
    parser.add_argument("--expect-ffmpeg", default="")
    parser.add_argument("--no-blender", action="store_true")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    data = collect(args.blender, Path.cwd(), output, not args.no_blender,
                   args.ffmpeg, args.ffprobe, args.expect_blender, args.expect_ffmpeg)
    target = output / "runtime.json"
    target.write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps({"runtime": str(target), "warnings": data["warnings"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
