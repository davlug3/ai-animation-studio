"""Confined native workspace revision APIs. Existing engine validation is authoritative."""
import json
import shutil
import tempfile
from pathlib import Path
from .production_runtime import Runtime
from .media_contracts import identifier

def import_project(runtime, repository, project, source):
    identifier(source)
    identifier(project)
    for folder in ("workspace","benchmarks"):
        root=(Path(repository)/folder).resolve()
        candidate=(root/source).resolve()
        if candidate.is_relative_to(root) and (candidate/"production.json").is_file():
            return runtime.import_native(project,candidate)
    raise ValueError("Unknown local native source")

def sources(repository):
    return sorted({p.name for folder in ("workspace","benchmarks")
                   for p in (Path(repository)/folder).glob("*")
                   if p.is_dir() and not p.is_symlink() and (p/"production.json").is_file()
                   and (p/"brief.json").is_file()})

def document(runtime, project, revision=None):
    data=runtime.projects.get(project,revision)
    if data["project"]["mode"] != "native":
        return data
    source=runtime.resolve_native({"project":project,"revision":data["revision"]["id"]})
    data["spec"]=json.loads((source/"production.json").read_text())
    from .spec import load_v2
    _,catalog=load_v2(source/"production.json")
    data["editing_assets"]=[{"id":a["id"],"parts":[p["id"] for p in a.get("parts",[]) if not p.get("bone")],"bones":[b["id"] for b in a.get("rig",{}).get("bones",[])],"clips":a.get("rig",{}).get("clips",[]),"controls":a.get("rig",{}).get("ik",[])} for a in catalog["assets"]]
    schema=json.loads((Path(__file__).parent/"schemas"/"production.schema.json").read_text())
    data["physics_schema"]=schema["properties"]["scenes"]["items"]["properties"]["physics"]
    return data

def revise(runtime, project, expected_head, spec, rig_clips=None):
    if not isinstance(spec,dict):
        raise ValueError("Expected native production specification")
    from .workspace_parameters import validate
    validate(spec)
    old=runtime.resolve_native({"project":project,"revision":expected_head})
    if runtime.projects.get(project)["project"]["head"] != expected_head:
        raise ValueError("Revision conflict")
    with tempfile.TemporaryDirectory(dir=runtime.root) as tmp:
        target=Path(tmp)/"source"
        shutil.copytree(old,target)
        (target/"production.json").write_text(json.dumps(spec,allow_nan=False))
        if rig_clips is not None:
            if not isinstance(rig_clips,dict) or len(rig_clips)>256:
                raise ValueError("Expected bounded rig clip map")
            from .spec import safe_path
            original=json.loads((old/"production.json").read_text())
            if original["asset_catalog"]!=spec["asset_catalog"]:
                raise ValueError("Cannot redirect catalog during rig editing")
            catalog_path=safe_path(target,spec["asset_catalog"])
            catalog=json.loads(catalog_path.read_text())
            assets={a["id"]:a for a in catalog["assets"]}
            for asset_id,clips in rig_clips.items():
                asset=assets.get(asset_id)
                if not asset or not asset.get("rig") or not isinstance(clips,list) or len(clips)>256:
                    raise ValueError("Invalid rig clip edit")
                asset["rig"]["clips"]=clips
            catalog_path.write_text(json.dumps(catalog,allow_nan=False))
        return runtime.import_native(project,target,expected_head)

def revisions(runtime, project):
    runtime.projects.get(project)
    with runtime.projects.transaction() as db:
        return [dict(row) for row in db.execute("SELECT id,parent,sha256 FROM revisions WHERE project=? ORDER BY rowid DESC",(project,))]

def create_linked(runtime, project, mode, session, native_project=None):
    identifier(project)
    identifier(session)
    if mode not in ("assisted","hybrid"):
        raise ValueError("Unsupported linked mode")
    root=(runtime.root/"assisted").resolve()
    path=(root/session/"session.json").resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Unknown assisted session")
    link={"kind":"linked-session","session":session}
    if mode=="hybrid":
        data=runtime.projects.get(native_project)
        if data["project"]["mode"]!="native":
            raise ValueError("Expected native project")
        link["native"]={"project":native_project,"revision":data["revision"]["id"]}
    return runtime.projects.create(project,mode,link)

def queue_linked_native(runtime, project, revision):
    data=runtime.projects.get(project,revision)
    link=data["revision"]["document"]
    if data["project"]["mode"]!="hybrid" or link.get("kind")!="linked-session":
        raise ValueError("Expected hybrid project")
    native=link["native"]
    return runtime.submit_native(native["project"],native["revision"])
