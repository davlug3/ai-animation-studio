"""Non-destructive reuse of pinned native catalog entries with explicit rights policy."""
import json
import re
import shutil
import tempfile
from pathlib import Path
from .asset_library import AssetLibrary
from .artifact_integrity import artifact
from .spec import safe_path, schema_check

# Conservative default: licenses requiring attribution, share-alike or bespoke
# terms require human review; do not infer permission from a filename.
ALLOWED={"CC0-1.0","CC-BY-4.0","CC-BY-3.0","MIT","Apache-2.0","Original project asset","original","public-domain"}
def require_license(value):
    if value not in ALLOWED:
        raise ValueError("License requires separate rights review")

def _read(p):return json.loads(p.read_text())
def _write(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False))
def _id(value):
    if not isinstance(value,str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,63}",value):raise ValueError("Invalid native identifier")
    return value

def reuse(runtime,project,revision,asset,version,entry,scene=None,instance=None,material_target=None):
    library=AssetLibrary(runtime.root)
    bundle,row=library.resolve(asset,version)
    library.closure(asset,version)
    if row["kind"]!="catalog":raise ValueError("Select a native catalog")
    source_spec=_read(bundle/"production.json")
    source_catalog=safe_path(bundle,source_spec["asset_catalog"])
    catalog=_read(source_catalog)
    schema_check(catalog,"assets")
    original=runtime.resolve_native({"project":project,"revision":revision})
    if runtime.projects.get(project)["project"]["head"]!=revision:raise ValueError("Revision conflict")
    with tempfile.TemporaryDirectory(dir=runtime.root) as tmp:
        target=Path(tmp)/"source";shutil.copytree(original,target)
        spec=_read(target/"production.json")
        cat_path=safe_path(target,spec["asset_catalog"])
        dest=_read(cat_path)
        provenance_path=target/"provenance.json"
        provenance=_read(provenance_path) if provenance_path.exists() else {"version":1,"files":[]}
        source_provenance={a["path"]:a for a in _read(bundle/"provenance.json")["files"]} if (bundle/"provenance.json").exists() else {}
        # Existing untracked external files must not be silently blessed.
        from .director import inspect_plan
        previous=inspect_plan(original)
        if previous["provenance"]["status"]=="missing":
            base={ "brief.json","production.json",spec["asset_catalog"],"quality.json"}
            if set(previous["inputs"])-base:raise ValueError("Existing target has untracked external files")
        def copy_file(path):
            src=safe_path(source_catalog.parent,path)
            rel=src.relative_to(bundle).as_posix()
            evidence=source_provenance.get(rel)
            if not evidence:raise ValueError("Missing external-file provenance")
            require_license(evidence["license"])
            actual=artifact(bundle,rel)
            if actual["sha256"]!=evidence["sha256"]:raise ValueError("Source provenance mismatch")
            local=cat_path.parent/"library"/version/rel
            local.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,local)
            record=dict(evidence,path=local.relative_to(target).as_posix())
            if not any(x["path"]==record["path"] for x in provenance["files"]):provenance["files"].append(record)
            return local.relative_to(cat_path.parent).as_posix()
        def unique(items,name):
            occupied={x["id"] for x in items}
            if name not in occupied:return name
            for i in range(2,10000):
                candidate=name[:54]+"_"+str(i)
                if candidate not in occupied:return candidate
            raise ValueError("Too many conflicting names")
        def add_material(mid):
            m=next((x for x in catalog["materials"] if x["id"]==mid),None)
            if m is None:raise ValueError("Unknown material")
            m=json.loads(json.dumps(m))
            m["id"]=unique(dest["materials"],m["id"])
            if "maps" in m:m["maps"]={k:copy_file(v) for k,v in m["maps"].items()}
            dest["materials"].append(m)
            return m["id"]
        if material_target is not None:
            # Apply only to an explicit procedural part; shared asset definition
            # affects every instance, so clone it for the selected instance.
            sc=next(x for x in spec["scenes"] if x["id"]==scene)
            ob=next(x for x in sc["instances"] if x["id"]==instance)
            source=next(x for x in dest["assets"] if x["id"]==ob["asset"])
            if source["kind"]!="procedural":raise ValueError("Procedural part required")
            clone=json.loads(json.dumps(source));clone["id"]=unique(dest["assets"],source["id"]+"_material")
            part=next(x for x in clone["parts"] if x["id"]==material_target)
            part["material"]=add_material(entry)
            dest["assets"].append(clone);ob["asset"]=clone["id"]
        else:
            a=next((x for x in catalog["assets"] if x["id"]==entry),None)
            if a is None:raise ValueError("Unknown asset entry")
            a=json.loads(json.dumps(a));require_license(a["license"])
            a["id"]=unique(dest["assets"],a["id"])
            mapping={}
            for p in [*a.get("parts",[]),*a.get("skins",[])]:
                mid=p["material"]
                if mid not in mapping:mapping[mid]=add_material(mid)
                p["material"]=mapping[mid]
            if "source" in a:a["source"]=copy_file(a["source"])
            dest["assets"].append(a)
            sc=next(x for x in spec["scenes"] if x["id"]==scene)
            iid=_id(instance)
            if any(x["id"]==iid for x in sc["instances"]):raise ValueError("Instance ID already exists")
            sc["instances"].append({"id":iid,"asset":a["id"],"transform":{"location":[0,0,0]}})
        # Pin the exact library bundle in the existing input fingerprint by
        # recording its immutable identifier on a small provenance evidence file.
        evidence_path=target/"library-evidence"/(version+".json")
        evidence_path.parent.mkdir(exist_ok=True)
        _write(evidence_path,{"asset":asset,"version":version,"metadata":row["document"]})
        rel=evidence_path.relative_to(target).as_posix()
        if not any(x["path"]==rel for x in provenance["files"]):
            provenance["files"].append({"path":rel,"sha256":artifact(target,rel)["sha256"],"source":f"Local asset library {asset}/{version}","author":"Asset library metadata","license":"Original project asset"})
        _write(provenance_path,provenance);_write(cat_path,dest);_write(target/"production.json",spec)
        return runtime.import_native(project,target,revision)
