"""Shared native/Termux PRoot Blender command construction."""
import os
import shutil
from pathlib import Path


def command(blender, args, mounts=()):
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
