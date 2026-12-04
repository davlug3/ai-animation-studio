"""Opt-in provenance manifest for external project files."""
import hashlib
import json
from pathlib import Path
from .spec import safe_path

def sha256(path):
    with open(path,"rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def verify_manifest(project, required_paths=()):
    project=Path(project).resolve()
    manifest=project/"provenance.json"
    if not manifest.exists():
        return {"status":"missing","files":[]}
    data=json.loads(manifest.read_text())
    if data.get("version")!=1 or not isinstance(data.get("files"),list):
        raise ValueError("Invalid provenance manifest")
    seen=set(); entries=[]
    for item in data["files"]:
        for field in ("path","source","license","author","sha256"):
            if not isinstance(item.get(field),str) or not item[field].strip():
                raise ValueError("Missing provenance field: "+field)
        path=safe_path(project,item["path"])
        rel=str(path.relative_to(project))
        if rel in seen:raise ValueError("Duplicate provenance path: "+rel)
        seen.add(rel)
        if sha256(path)!=item["sha256"]:raise ValueError("Asset checksum mismatch: "+rel)
        entries.append(dict(item,path=rel))
    missing=set(required_paths)-seen
    if missing:raise ValueError("Untracked external assets: "+", ".join(sorted(missing)))
    return {"status":"verified","files":entries}
