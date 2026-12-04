#!/usr/bin/env python3
"""Fetch pinned CC0 assets atomically; skip verified files, repair corrupt files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"benchmarks/outdoor-realism"

def matches(path,entry):
    if not path.is_file() or path.stat().st_size!=entry["bytes"]:
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()==entry["sha256"]

def download(project,entry,verify_only=False):
    target=(project/entry["path"]).resolve()
    if not target.is_relative_to((project/"sources").resolve()):
        raise ValueError("Download path escapes sources: "+entry["path"])
    if matches(target,entry):
        print("verified:",entry["path"])
        return False
    if verify_only:
        raise ValueError("Missing or corrupt: "+entry["path"])
    target.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=target.name+".",suffix=".part",dir=target.parent)
    os.close(fd)
    try:
        subprocess.run(["curl","--fail","--location","--silent","--show-error","--retry","3","--connect-timeout","15","--max-time","180",entry["source"],"-o",tmp],check=True)
        if not matches(Path(tmp),entry):
            raise ValueError("Checksum or size mismatch: "+entry["path"])
        os.replace(tmp,target)
        print("downloaded:",entry["path"])
        return True
    finally:
        Path(tmp).unlink(missing_ok=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only",action="store_true")
    args=parser.parse_args()
    lock=json.loads((PROJECT/"downloads.lock.json").read_text())
    if lock.get("version")!=1:raise ValueError("Unsupported lock version")
    count=sum(download(PROJECT,e,args.verify_only) for e in lock["files"])
    print(f"{len(lock['files'])} verified; {count} downloaded")

if __name__=="__main__":main()
