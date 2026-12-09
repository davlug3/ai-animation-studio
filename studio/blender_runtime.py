"""Shared native/Termux PRoot Blender command construction."""
import os
import shutil
import subprocess
import base64
import json
from pathlib import Path


def windows_interop(blender):
    return os.name == "posix" and str(blender).lower().endswith(".exe") and bool(shutil.which("wslpath"))


def windows_path(value):
    return subprocess.check_output(["wslpath", "-w", str(Path(value).resolve())], text=True).strip()


def command(blender, args, mounts=()):
    if windows_interop(blender):
        translated = [windows_path(a) if str(a).startswith("/") else str(a) for a in args]
        marker = os.environ.get("REELER_WINDOWS_CANCEL_MARKER")
        if marker:
            python = os.environ.get("REELER_WINDOWS_PYTHON")
            if not python:
                choices = sorted(Path(blender).resolve().parent.glob("*/python/bin/python.exe"))
                if not choices:
                    raise RuntimeError("Windows Python required for supervised Blender")
                python = str(choices[-1])
            payload = base64.b64encode(json.dumps({"exe": windows_path(blender), "args": translated, "cancel": windows_path(marker)}).encode()).decode()
            return [python, windows_path(Path(__file__).with_name("windows_blender_supervisor.py")), payload]
        return [str(blender), *translated]
    if blender!="blender" or shutil.which(blender):
        return [blender,*map(str,args)]
    if not (os.environ.get("PREFIX","").startswith("/data/data/com.termux/") and shutil.which("proot-distro")):
        raise RuntimeError("Blender not found; install it or specify --blender")
    prefix=["proot-distro","login","ubuntu"]
    mappings=[]
    for index,root in enumerate(dict.fromkeys(Path(p).resolve() for p in mounts)):
        target=Path(f"/studio-mount-{index}")
        prefix.extend(["--bind",f"{root}:{target}"])
        mappings.append((root,target))
    def translate(value):
        value=str(value)
        if value.startswith("/"):
            p=Path(value).resolve()
            for root,target in sorted(mappings,key=lambda m:len(m[0].parts),reverse=True):
                if p.is_relative_to(root):return str(target/p.relative_to(root))
            raise ValueError("Unmapped Blender path: "+value)
        return value
    return prefix+["--","/usr/bin/blender"]+[translate(a) for a in args]
