"""Host-scoped persistent rendering preferences; executable paths are operator-owned."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from .probe import blender_probe
from .blender_runtime import windows_interop

DEVICES = ("CPU", "CUDA", "OPTIX")

def runtimes():
    result = {"linux": os.environ.get("REELER_BLENDER", "blender")}
    windows = os.environ.get("REELER_WINDOWS_BLENDER")
    if windows and windows_interop(windows):
        result["windows"] = windows
    return result

def executable(runtime="linux"):
    if runtime not in runtimes():
        raise ValueError("Configured rendering runtime unavailable")
    return runtimes()[runtime]

def _connect(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "render-preferences.sqlite")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS preferences (id INTEGER PRIMARY KEY CHECK(id=1), device TEXT NOT NULL, runtime TEXT NOT NULL DEFAULT 'linux')")
        if "runtime" not in {r[1] for r in db.execute("PRAGMA table_info(preferences)")}:
            db.execute("ALTER TABLE preferences ADD COLUMN runtime TEXT NOT NULL DEFAULT 'linux'")
    return db

def load(root):
    with closing(_connect(root)) as db:
        row = db.execute("SELECT device,runtime FROM preferences WHERE id=1").fetchone()
    device,runtime = row or ("CPU","linux")
    return {"device": device, "runtime": runtime, "blender": runtimes().get(runtime), "runtimes": runtimes()}

def save(root, device, runtime="linux"):
    executable(runtime)
    if device not in DEVICES:
        raise ValueError("Unsupported native render device")
    if device != "CPU" and device not in discover(runtime)["devices"]:
        raise ValueError("Requested GPU not detected by configured Blender")
    with closing(_connect(root)) as db, db:
        db.execute("INSERT INTO preferences (id,device,runtime) VALUES (1,?,?) ON CONFLICT(id) DO UPDATE SET device=excluded.device,runtime=excluded.runtime", (device,runtime))
    return load(root)

def discover(runtime="linux"):
    blender = executable(runtime)
    with TemporaryDirectory() as tmp:
        data = blender_probe(blender, destination=Path(tmp)/"probe.json")
    found = data.get("cycles_devices", {}).get("gpu_devices", [])
    return {"available": bool(data.get("available")), "devices": ["CPU"] + [d for d in DEVICES[1:] if any(x["type"] == d for x in found)],
            "gpu_devices": found, "blender": blender, "version": data.get("version"),
            "error": data.get("error")}
