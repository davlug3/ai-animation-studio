"""Semantic checks for rigid skeletal assets and motion clips."""
def validate_rig(asset, require, index, ordered):
    rig=asset.get("rig")
    if not rig:
        require(not asset.get("skins"),asset["id"],"skin requires rig")
        require(not any("bone" in p for p in asset.get("parts",[])),asset["id"],"bone binding requires rig")
        return
    require(asset["kind"]=="procedural",asset["id"],"rig requires procedural asset")
    bones=index(rig["bones"],"bones")
    for skin in index(asset.get("skins",[]),"skins").values():
        sid=skin["id"]; n=len(skin["vertices"])
        require(len(skin["weights"])==n,sid,"one weight list per vertex")
        for face in skin["faces"]:
            require(len(set(face))==len(face) and all(i<n for i in face),sid,"invalid face indices")
        for weights in skin["weights"]:
            names=[w["bone"] for w in weights]
            require(len(set(names))==len(names) and all(b in bones for b in names),sid,"invalid skin bone references")
            require(abs(sum(w["weight"] for w in weights)-1)<1e-6,sid,"skin weights must sum to one")
    controls=index(rig.get("ik",[]),"IK controls")
    for b in bones.values():
        require(b["head"]!=b["tail"],b["id"],"zero length bone")
        seen={b["id"]}; parent=b.get("parent")
        while parent:
            require(parent in bones and parent not in seen,b["id"],"unknown or cyclic bone parent")
            seen.add(parent); parent=bones[parent].get("parent")
        lo=b.get("limit_min_deg"); hi=b.get("limit_max_deg")
        require((lo is None)==(hi is None),b["id"],"both joint limits required")
        if lo is not None: require(all(-180<=x<=y<=180 for x,y in zip(lo,hi)),b["id"],"invalid joint limits")
    for p in asset["parts"]:
        if "bone" in p:
            require(p["bone"] in bones and "parent" not in p,p["id"],"invalid bone binding or conflicting parent")
    used=set()
    for c in controls.values():
        b=c["bone"]
        for _ in range(c["chain_length"]):
            require(b in bones and b not in used,c["id"],"invalid or overlapping IK chain")
            used.add(b); b=bones[b].get("parent")
    for clip in index(rig.get("clips",[]),"clips").values():
        targets=set()
        for t in clip["tracks"]:
            require(("bone" in t)!=("control" in t),clip["id"],"select one motion target")
            target=("bone",t["bone"]) if "bone" in t else ("control",t["control"])
            require(target not in targets,clip["id"],"duplicate motion target"); targets.add(target)
            require(target[1] in (bones if target[0]=="bone" else controls),clip["id"],"unknown motion target")
            require(target[0]!="bone" or target[1] not in used,clip["id"],"FK track conflicts with IK")
            ordered(t["keys"],clip["frames"],clip["id"])
            field="rotation_deg" if target[0]=="bone" else "location"
            require(all(set(k)=={"frame",field} for k in t["keys"]),clip["id"],"invalid motion key fields")
