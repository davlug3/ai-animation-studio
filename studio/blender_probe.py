"""Probe the actual Blender runtime from inside Blender.

Run headless: ``blender -b --factory-startup --python blender_probe.py -- <out.json>``.
Reports build features, render engines, Cycles devices and solver availability so
host-side capability claims can be checked against the runtime actually used.
"""
import json
import sys
from pathlib import Path

import bpy


def _safe(call, default=None):
    try:
        return call()
    except Exception as exc:  # pragma: no cover - depends on build
        return {"error": str(exc)} if default is None else default


def _build_options():
    options = {}
    for name in ("cycles", "openvdb", "ffmpeg", "freestyle", "alembic", "usd", "fluid", "bullet"):
        options[name] = bool(getattr(bpy.app.build_options, name, False))
    return options


def _engines():
    scene = bpy.context.scene
    original = scene.render.engine
    engines = sorted(
        item.identifier
        for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    )
    cycles_usable = False
    error = None
    try:
        scene.render.engine = "CYCLES"
        cycles_usable = scene.render.engine == "CYCLES"
    except Exception as exc:
        error = str(exc)
    finally:
        try:
            scene.render.engine = original
        except Exception:
            pass
    return {"enum": engines, "cycles_usable": cycles_usable,
            "cycles_error": error, "addons": sorted(bpy.context.preferences.addons.keys())}


def _cycles_devices():
    addon = bpy.context.preferences.addons.get("cycles")
    if addon is None:
        return {"available": False, "reason": "cycles addon not loaded"}
    try:
        prefs = addon.preferences
        prefs.refresh_devices()
        devices = [
            {"type": device.type, "name": device.name, "use": bool(device.use)}
            for device in prefs.devices
        ]
    except Exception as exc:
        return {"available": False, "error": str(exc)}
    return {
        "available": True,
        "compute_device_types": ["CPU", "CUDA", "OPTIX", "HIP", "METAL", "ONEAPI"],
        "devices": devices,
        "gpu_devices": [d for d in devices if d["type"] != "CPU"],
    }


def probe():
    scene = bpy.context.scene
    return {
        "version": bpy.app.version_string,
        "version_tuple": list(bpy.app.version),
        "python": sys.version.split()[0],
        "build_options": _build_options(),
        "engines": _engines(),
        "current_engine": scene.render.engine,
        "cycles_devices": _cycles_devices(),
        "solvers": {
            "rigid_body": hasattr(bpy.types, "RigidBodyObject"),
            "fluid_settings": hasattr(bpy.types, "FluidSettings"),
            "fluid_domain": hasattr(bpy.types, "FluidDomainSettings"),
            "mantaflow_cache": hasattr(bpy.types, "FluidDomainSettings"),
            "cloth_modifier": hasattr(bpy.types, "ClothModifier"),
            "soft_body_modifier": hasattr(bpy.types, "SoftBodyModifier"),
        },
    }


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    destination = Path(args[0])
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(probe(), indent=2) + "\n")
