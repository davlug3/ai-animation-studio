"""Controlled import of local inbox bundles and existing native catalogs."""
from pathlib import Path
import json
from .asset_library import AssetLibrary
from .media_contracts import identifier
from .artifact_integrity import artifact

def inbox(root):
    root=Path(root)/"asset-inbox";root.mkdir(parents=True,exist_ok=True)
    return root.resolve()

def sources(root):
    base=inbox(root)
    return sorted(p.name for p in base.iterdir() if p.is_dir() and not p.is_symlink())

def publish_inbox(root,data):
    base=inbox(root)
    source=(base/identifier(data["source"])).resolve()
    if not source.is_relative_to(base) or not source.is_dir():raise ValueError("Unknown inbox bundle")
    return AssetLibrary(root).publish(source,data["asset"],data["kind"],data["title"],data["paths"],data["provenance"],data.get("dependencies",[]),data.get("tags",[]))

def source_files(root,name):
    base=inbox(root);source=(base/identifier(name)).resolve()
    if not source.is_relative_to(base) or not source.is_dir():raise ValueError("Unknown inbox bundle")
    return sorted(p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(source))[:500]

def publish_native(runtime,project,revision,asset,title):
    source=runtime.resolve_native({"project":project,"revision":revision})
    from .director import inspect_plan
    plan=inspect_plan(source)
    spec=json.loads((source/"production.json").read_text())
    # Preserve the complete validated native source closure; this is a reusable catalog bundle, not an isolated model.
    provenance={"source":f"Native project {project} revision {revision}","author":"Project contributors (declared)","license":"See bundled catalog and provenance; not independently cleared"}
    return AssetLibrary(runtime.root).publish(source,asset,"catalog",title,sorted(plan["inputs"]),provenance)
