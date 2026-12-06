"""Dependency-free validator for the JSON Schema subset used by our v2 files."""
import json
import math
import re
from pathlib import Path

class SpecError(ValueError):
    pass

def require(ok, path, message):
    if not ok:
        raise SpecError(f"{path}: {message}")

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def check(value, schema, path="$"):
    types = {"object": dict, "array": list, "string": str, "integer": int,
             "number": (int, float), "boolean": bool}
    t = schema.get("type")
    if t:
        require(isinstance(value, types[t]) and (t not in ("number", "integer") or type(value) is not bool), path, f"expected {t}")
    if "const" in schema:
        require(type(value) is type(schema["const"]) and value == schema["const"], path, f"expected {schema['const']}")
    if "enum" in schema:
        require(value in schema["enum"], path, f"expected one of {schema['enum']}")
    if t in ("number", "integer"):
        require(math.isfinite(value), path, "must be finite")
        for key, op in (("minimum", lambda a,b:a>=b), ("maximum", lambda a,b:a<=b)):
            if key in schema:
                require(op(value,schema[key]), path, f"{key} {schema[key]}")
    if t == "string":
        require(len(value)>=schema.get("minLength",0),path,"string too short")
        if "pattern" in schema:
            require(re.fullmatch(schema["pattern"],value) is not None,path,"invalid identifier")
    if t == "array":
        require(schema.get("minItems",0)<=len(value)<=schema.get("maxItems",len(value)),path,"invalid array length")
        for i,item in enumerate(value):
            check(item,schema["items"],f"{path}[{i}]")
    if t == "object":
        props=schema["properties"]
        require(not set(schema.get("required",[]))-value.keys(),path,"missing fields: "+str(sorted(set(schema.get("required",[]))-value.keys())))
        require(not value.keys()-props.keys(),path,"unknown fields: "+str(sorted(value.keys()-props.keys())))
        for k,v in value.items():
            check(v,props[k],f"{path}.{k}")

def schema_check(value,name):
    check(value,read(Path(__file__).with_name("schemas")/(name+".schema.json")),name)

def index(items,path):
    result={}
    for item in items:
        k=item["id"]
        require(k not in result,path,f"duplicate id {k}")
        result[k]=item
    return result

def safe_path(root,value):
    p=Path(value)
    require(not p.is_absolute(),value,"must be relative")
    result=(root/p).resolve()
    require(result.is_relative_to(root.resolve()),value,"path escapes project")
    require(result.is_file(),value,"file not found")
    return result

def ordered(keys,frames,path):
    ns=[k["frame"] for k in keys]
    require(ns==sorted(set(ns)) and ns[-1]<=frames,path,"frames must be unique, increasing and within shot")
    require(ns[0]==1,path,"first key must be at frame 1")

def load_v2(path):
    path=Path(path).resolve()
    d=read(path); schema_check(d,"production")
    cat_path=safe_path(path.parent,d["asset_catalog"])
    cat=read(cat_path); schema_check(cat,"assets")
    materials=index(cat["materials"],"materials")
    for material in materials.values():
        if "maps" in material:
            material["_map_paths"]={k:str(safe_path(cat_path.parent,v)) for k,v in material["maps"].items()}
    assets=index(cat["assets"],"assets")
    try:
        from .rig_spec import validate_rig
    except ImportError:
        from rig_spec import validate_rig
    for a in assets.values():
        validate_rig(a,require,index,ordered)
        for skin in a.get("skins",[]):
            require(skin["material"] in materials,skin["id"],"unknown skin material")
        if a["kind"]=="blend_collection":
            require("source" in a and "collection" in a and "parts" not in a,a["id"],"blend collection requires source and collection only")
            a["_source_path"]=str(safe_path(cat_path.parent,a["source"]))
            continue
        require("parts" in a and "source" not in a and "collection" not in a,a["id"],"procedural asset requires parts only")
        parts=index(a["parts"],a["id"])
        try:
            from .modifiers import validate_modifiers
        except ImportError:
            from modifiers import validate_modifiers
        validate_modifiers(parts,require)
        for p in parts.values():
            try:
                from .geometry import VALIDATORS
            except ImportError:
                from geometry import VALIDATORS
            for kind, validate in VALIDATORS.items():
                require((kind in p) == (p["primitive"] == kind),p["id"],kind+" parameters required only for "+kind+" primitive")
                if kind in p:
                    try:
                        validate(p[kind])
                    except ValueError as exc:
                        raise SpecError(f"{p['id']}: {exc}") from exc
            require(p["material"] in materials,p["id"],"unknown material")
            seen={p["id"]}; parent=p.get("parent")
            while parent is not None:
                require(parent in parts and parent not in seen,p["id"],"unknown or cyclic parent")
                seen.add(parent); parent=parts[parent].get("parent")
    scenes=index(d["scenes"],"scenes")
    for s in scenes.values():
        if "hdri" in s:
            require("sky" not in s,s["id"],"choose sky or HDRI")
            s["_hdri_path"]=str(safe_path(path.parent,s["hdri"]["path"]))
        instances=index(s["instances"],s["id"])
        for instance in instances.values():
            if "ground_contact" in instance:
                terrain=instance["ground_contact"]["terrain"]
                require(terrain in instances and list(instances).index(terrain)<list(instances).index(instance["id"]),instance["id"],"ground contact terrain must precede instance")
                require(assets[instance["asset"]]["kind"]=="blend_collection",instance["id"],"ground contact currently supports collection assets")
        for scatter in index(s.get("scatter",[]),s["id"]+".scatter").values():
            require(scatter["terrain"] in instances,scatter["id"],"unknown terrain instance")
            require(all(l["asset"] in assets for l in scatter["lod"]),scatter["id"],"unknown LOD asset")
            if scatter.get("ground_contact"):
                require(all(assets[l["asset"]]["kind"]=="blend_collection" for l in scatter["lod"]),scatter["id"],"ground contact currently supports collection assets")
            require(scatter["bounds"][0]<scatter["bounds"][2] and scatter["bounds"][1]<scatter["bounds"][3],scatter["id"],"invalid bounds")
            require(all(a<c and b<d for a,b,c,d in scatter.get("exclude",[])),scatter["id"],"invalid exclusion bounds")
            scale=scatter.get("scale_range",[1,1])
            require(scale[0]<=scale[1],scatter["id"],"invalid scale range")
            require(not any(k.startswith(scatter["id"]+"_") for k in instances),scatter["id"],"scatter ID conflicts with instance")

        index(s["lights"],s["id"]+" lights")
        for i in instances.values():
            require(i["asset"] in assets,i["id"],"unknown asset")
        physics_targets=set()
        for body in s.get("physics",{}).get("bodies",[]):
            target=(body["instance"],body["part"])
            require(target not in physics_targets,s["id"],"duplicate rigid body")
            physics_targets.add(target)
            require(target[0] in instances,s["id"],"unknown rigid body instance")
            asset=assets[instances[target[0]]["asset"]]
            require(asset["kind"]=="procedural" and len(asset["parts"])==1 and not asset.get("rig"),s["id"],"rigid body requires single-part unrigged procedural asset")
            require(asset["parts"][0]["id"]==target[1],s["id"],"unknown rigid body part")
            require(body.get("shape")!="MESH" or body["type"]=="PASSIVE",s["id"],"mesh collision supported for passive bodies only")
        index(s.get("physics",{}).get("fields",[]),s["id"]+" force fields")
        cloth_targets=set()
        for field in ("cloth","soft_bodies","colliders"):
            for cfg in s.get("physics",{}).get(field,[]):
                target=(cfg["instance"],cfg["part"])
                require(target not in cloth_targets and target not in physics_targets,s["id"],"duplicate or conflicting physics target")
                cloth_targets.add(target)
                require(target[0] in instances,s["id"],"unknown physics instance")
                asset=assets[instances[target[0]]["asset"]]
                require(asset["kind"]=="procedural" and not asset.get("rig"),s["id"],"cloth/collider requires unrigged procedural geometry")
                part=next((p for p in asset["parts"] if p["id"]==target[1]),None)
                require(part is not None,s["id"],"unknown physics part")
                if field=="soft_bodies":require(cfg.get("step_min",10)<=cfg.get("step_max",300),s["id"],"soft body solver step limits reversed")
                if field in ("cloth","soft_bodies"):
                    require(part["primitive"]=="mesh" and not part.get("modifiers") and not part.get("bevel"),s["id"],"deformable physics requires explicit mesh without geometry modifiers")
                    require(all(i<len(part["mesh"]["vertices"]) for i in cfg.get("pin_vertices",[])),s["id"],"invalid cloth pin vertex")
        fluid=s.get("physics",{}).get("fluid")
        if fluid:
            domain=fluid["domain"]
            for item in [domain,*fluid["flows"],*fluid.get("effectors",[])]:
                target=(item["instance"],item["part"])
                require(target not in cloth_targets and target not in physics_targets,s["id"],"conflicting fluid target")
                cloth_targets.add(target)
                require(target[0] in instances,s["id"],"unknown fluid instance")
                asset=assets[instances[target[0]]["asset"]]
                require(asset["kind"]=="procedural" and not asset.get("rig") and any(p["id"]==target[1] for p in asset["parts"]),s["id"],"invalid fluid mesh")
            for flow in fluid["flows"]:
                require((flow["type"]=="LIQUID")==(domain["type"]=="LIQUID"),s["id"],"flow/domain type mismatch")
        body_types={b["instance"]:b["type"] for b in s.get("physics",{}).get("bodies",[])}
        for c in index(s.get("physics",{}).get("constraints",[]),s["id"]+" constraints").values():
            a,b=c["body_a"],c["body_b"]
            require(a!=b and a in body_types and b in body_types,c["id"],"constraint requires distinct existing rigid bodies")
            require("ACTIVE" in (body_types[a],body_types[b]),c["id"],"constraint needs an active body")
            for field,kind in (("hinge_limits_deg","HINGE"),("slider_limits_m","SLIDER"),("spring_axes","GENERIC_SPRING")):
                require(field not in c or c["type"]==kind,c["id"],"constraint parameter incompatible with type")
            for field in ("hinge_limits_deg","slider_limits_m"):
                if field in c:require(c[field][0]<=c[field][1],c["id"],"reversed constraint limits")
            if c["type"]=="GENERIC_SPRING":
                require(bool(c.get("spring_axes")),c["id"],"spring axes required")
                for axis in c["spring_axes"].values():
                    if "limits_m" in axis:require(axis["limits_m"][0]<=axis["limits_m"][1],c["id"],"reversed spring limits")
        for l in s["lights"]:
            require(l["location"]!=l["target"],l["id"],"light target equals location")
    for shot in index(d["shots"],"shots").values():
        sid=shot["id"]; require(shot["scene"] in scenes,sid,"unknown scene")
        instances=index(scenes[shot["scene"]]["instances"],sid)
        ordered(shot["camera"]["keys"],shot["frames"],sid+" camera")
        for k in shot["camera"]["keys"]:
            require(k["location"]!=k["target"],sid,"camera target equals location")
        motions={}
        for motion in shot.get("motions",[]):
            i=motion["instance"]
            require(i in instances,sid,"unknown motion instance")
            motions.setdefault(i,[]).append(motion)
            clips=index(assets[instances[i]["asset"]].get("rig",{}).get("clips",[]),"clips")
            require(motion["clip"] in clips,sid,"unknown motion clip")
            require(motion["start_frame"]+clips[motion["clip"]]["frames"]-1<=shot["frames"],sid,"motion exceeds shot")
        try:
            from .motion import validate_sequence
        except ImportError:
            from motion import validate_sequence
        for i,seq in motions.items():
            clips=index(assets[instances[i]["asset"]]["rig"]["clips"],"clips")
            validate_sequence(seq,clips,require,sid)
        targets=set()
        for track in shot["animation"]:
            target=(track["instance"],track.get("part"))
            require(target not in targets,sid,"duplicate animation target")
            targets.add(target)
            require(not any(b["instance"]==target[0] for field in ("bodies","cloth","soft_bodies","colliders") for b in scenes[shot["scene"]].get("physics",{}).get(field,[])),sid,"physics instances cannot have transform animation")
            require(target[0] in instances,sid,"unknown animation instance")
            a=assets[instances[target[0]]["asset"]]
            if target[1] is not None:
                require(target[1] not in {p["id"] for p in a.get("parts",[]) if "bone" in p},sid,"animate bound parts through rig")
                require(target[1] in {p["id"] for p in a.get("parts",[])},sid,"unknown procedural part")
            ordered(track["keys"],shot["frames"],sid+" animation")
            fields=set(track["keys"][0])-{"frame"}
            require(bool(fields) and all(set(k)-{"frame"}==fields for k in track["keys"]),sid,"all track keys must use the same transform fields")
    return d,cat
