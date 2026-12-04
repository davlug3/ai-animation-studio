"""Apply narrowly scoped, validated edits to a new production project."""
import copy
import json
import shutil
from pathlib import Path
import tempfile
from .spec import load_v2, safe_path
from .capabilities import require_capabilities


def lookup(items, identifier):
    matches=[item for item in items if item["id"]==identifier]
    if len(matches)!=1:
        raise ValueError(f"Unknown or ambiguous target: {identifier}")
    return matches[0]


def apply_edits(production, catalog, edits):
    production,catalog=copy.deepcopy(production),copy.deepcopy(catalog)
    if not isinstance(edits,list) or not edits:
        raise ValueError("Expected a nonempty edits list")
    for edit in edits:
        kind=edit["kind"]
        changes=edit["changes"]
        if not isinstance(changes,dict) or not changes:
            raise ValueError("Expected nonempty changes object")
        if kind=="instance_transform":
            scene=lookup(production["scenes"],edit["scene"])
            target=lookup(scene["instances"],edit["id"])["transform"]
            allowed={"location","rotation_deg","scale"}
            selectors={"scene","id"}
        elif kind=="material":
            target=lookup(catalog["materials"],edit["id"])
            allowed={"base_color","metallic","roughness"}
            selectors={"id"}
        elif kind=="light":
            scene=lookup(production["scenes"],edit["scene"])
            target=lookup(scene["lights"],edit["id"])
            allowed={"location","target","power_w","size_m","color"}
            selectors={"scene","id"}
        elif kind=="render":
            target=production.setdefault("render",{})
            allowed={"samples","denoise"}
            selectors=set()
        elif kind=="asset_part":
            target=lookup(lookup(catalog["assets"],edit["asset"])["parts"],edit["id"])
            allowed={"lathe","torus","curve","mesh","bevel"}
            selectors={"asset","id"}
        elif kind=="camera":
            target=lookup(production["shots"],edit["id"])["camera"]
            allowed={"lens_mm","keys"}
            selectors={"id"}
        else:
            raise ValueError(f"Unsupported revision kind: {kind}")
        if set(edit)!={"kind","changes"}|selectors or not set(changes)<=allowed:
            raise ValueError(f"Unsupported fields for {kind}")
        target.update(changes)
    return production,catalog


def revise(project, destination, request):
    project=Path(project).resolve()
    destination=Path(destination).resolve()
    if destination.exists():
        raise FileExistsError(f"Revision destination already exists: {destination}")
    if destination.is_relative_to(project):
        raise ValueError("Revision destination must be outside source project")
    if set(request)!={"reason","edits"} or not isinstance(request["reason"],str) or not request["reason"].strip():
        raise ValueError("Revision requires reason and edits")
    production,catalog=load_v2(project/"production.json")
    catalog_path=safe_path(project,production["asset_catalog"])
    # Work on raw documents, not loader-resolved runtime fields.
    raw=json.loads(catalog_path.read_text())
    production,catalog=apply_edits(production,raw,request["edits"])
    brief=json.loads((project/"brief.json").read_text())
    require_capabilities(brief["required_capabilities"])
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        staging=Path(temp)/"project"
        shutil.copytree(project,staging)
        (staging/"production.json").write_text(json.dumps(production,indent=2)+"\n")
        (staging/catalog_path.relative_to(project)).write_text(json.dumps(catalog,indent=2)+"\n")
        (staging/"revision.json").write_text(json.dumps({"source":str(project),"request":request},indent=2)+"\n")
        load_v2(staging/"production.json")
        destination.mkdir()
        try:
            shutil.copytree(staging,destination,dirs_exist_ok=True)
        except Exception:
            shutil.rmtree(destination)
            raise
    return destination
