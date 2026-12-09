"""Revisioned creative plans: provider output is validated data, never executed."""
import json
from pathlib import Path
from .project_store import ProjectStore
from .asset_library import AssetLibrary
from .media_contracts import identifier

def store(root):
    return ProjectStore(Path(root)/"director-plans.sqlite")

def brief(data):
    if not isinstance(data,dict):raise ValueError("Brief object required")
    result={}
    for key in ("prompt","audience","tone","language"):
        value=data.get(key,"")
        if not isinstance(value,str) or not value.strip() or len(value)>8000:raise ValueError("Invalid "+key)
        result[key]=value.strip()
    for key,lo,hi in (("seconds",1,600),("fps",1,60)):
        value=data.get(key)
        if type(value) is not int or not lo<=value<=hi:raise ValueError("Invalid "+key)
        result[key]=value
    for key,values in (("aspect",("9:16","16:9","1:1")),("mode",("native","assisted","hybrid")),("factual_status",("fiction","factual","mixed"))):
        value=data.get(key)
        if value not in values:raise ValueError("Invalid "+key)
        result[key]=value
    return result

def response_schema(mode="hybrid"):
    """Provider-facing structural contract; semantic validation remains authoritative."""
    def obj(fields):
        return {"type":"object","properties":fields,"required":list(fields),"additionalProperties":False}
    def arr(items):
        return {"type":"array","items":items}
    text={"type":"string"}
    nonempty={"type":"string","minLength":1}
    ident={"type":"string","pattern":"^[A-Za-z0-9_-]{1,128}$"}
    shot=obj({"id":ident,"frames":{"type":"integer","minimum":1},"scene":nonempty,"action":nonempty,
              "narration":text,"camera":obj({"size":nonempty,"angle":nonempty,"movement":nonempty,"lens_mm":{"type":"number","minimum":1,"maximum":1000}}),
              "characters":arr(ident),"assets":arr(obj({"asset":ident,"version":ident})),
              "continuity_in":nonempty,"continuity_out":nonempty,
              "executor":{"type":"string","enum":["native","assisted"] if mode=="hybrid" else [mode]}})
    return obj({"story":nonempty,"characters":arr(obj({"id":ident,"description":nonempty})),
                "shots":{"type":"array","items":shot,"minItems":1,"maxItems":120},
                "claims":arr(obj({"claim":nonempty,"source":text,"status":{"type":"string","enum":["unverified","sourced"]}})),
                "limitations":arr(nonempty)})

def request(root,data):
    b=brief(data)
    library=AssetLibrary(root)
    # Bounded candidate metadata; no file contents, paths, or provider secrets.
    candidates=library.list(limit=200)
    terms=set((b["prompt"]+" "+b["tone"]).lower().split())
    candidates.sort(key=lambda a:len(terms & set((a["title"]+" "+" ".join(a["document"]["tags"])).lower().split())),reverse=True)
    assets=[{"asset":a["asset"],"version":a["version"],"kind":a["kind"],"title":a["title"],"tags":a["document"]["tags"],"license":a["document"]["provenance"]["license"]} for a in candidates[:100]]
    return {"contract":"reeler.director.plan.v1","brief":b,"asset_candidates":assets,"instructions":["Return a single JSON object with story, characters, shots, claims, limitations.","Story is a nonempty string. Characters: [{id,description}].","Shots: [{id,frames,scene,action,narration,camera:{size,angle,movement,lens_mm},characters:[ids],assets:[{asset,version}],continuity_in,continuity_out,executor}].","Total frames must equal seconds * fps. Each continuity_in must exactly equal the preceding continuity_out string, character for character. Executor native or assisted, consistent with mode. Use empty arrays for absent characters, assets, claims and limitations. Use an empty string for silent narration.","Claims: [{claim,source,status}] where status is unverified or sourced; source is a reference, not verification. Limitations: strings.","Do not invent asset versions. Report missing assets and unsupported capabilities in limitations. Do not execute tools or code."]}

def validate(root,b,plan):
    b=brief(b)
    if not isinstance(plan,dict) or set(plan)!={"story","characters","shots","claims","limitations"}:raise ValueError("Invalid plan fields")
    def string(x,maxlen=8000):
        if not isinstance(x,str) or not x.strip() or len(x)>maxlen:raise ValueError("Invalid plan text")
        return x
    string(plan["story"])
    chars=set()
    if not isinstance(plan["characters"],list) or len(plan["characters"])>100:raise ValueError("Invalid characters")
    for c in plan["characters"]:
        if not isinstance(c,dict) or set(c)!={"id","description"}:raise ValueError("Invalid character")
        cid=identifier(c["id"]);string(c["description"])
        if cid in chars:raise ValueError("Duplicate character")
        chars.add(cid)
    shots=plan["shots"]
    if not isinstance(shots,list) or not 1<=len(shots)<=120:raise ValueError("Invalid shot count")
    ids=set();total=0;last=None;previous_camera=None;warnings=[];library=AssetLibrary(root);seen=set()
    for shot in shots:
        if not isinstance(shot,dict) or set(shot)!={"id","frames","scene","action","narration","camera","characters","assets","continuity_in","continuity_out","executor"}:raise ValueError("Invalid shot fields")
        sid=identifier(shot["id"])
        if sid in ids:raise ValueError("Duplicate shot")
        ids.add(sid)
        if type(shot["frames"]) is not int or shot["frames"]<1:raise ValueError("Invalid shot duration")
        total+=shot["frames"]
        for key in ("scene","action","continuity_in","continuity_out"):string(shot[key])
        if not isinstance(shot["narration"],str) or len(shot["narration"])>8000:raise ValueError("Invalid narration")
        if last is not None and shot["continuity_in"]!=last:raise ValueError("Continuity mismatch at "+sid)
        last=shot["continuity_out"]
        camera=shot["camera"]
        if not isinstance(camera,dict) or set(camera)!={"size","angle","movement","lens_mm"}:raise ValueError("Invalid camera")
        for key in ("size","angle","movement"):string(camera[key],200)
        signature=(shot["scene"],camera["size"],camera["angle"],camera["movement"])
        if previous_camera==signature:warnings.append("Potential jump cut: "+sid)
        previous_camera=signature
        if shot["frames"]<b["fps"]//2:warnings.append("Very short shot: "+sid)
        lens=camera["lens_mm"]
        if type(lens) not in (int,float) or not 1<=lens<=1000:raise ValueError("Invalid lens")
        if shot["executor"] not in ("native","assisted") or (b["mode"]!="hybrid" and shot["executor"]!=b["mode"]):raise ValueError("Executor mismatch")
        if not isinstance(shot["characters"],list) or any(c not in chars for c in shot["characters"]):raise ValueError("Unknown character")
        if not isinstance(shot["assets"],list) or len(shot["assets"])>50:raise ValueError("Invalid assets")
        for a in shot["assets"]:
            if not isinstance(a,dict) or set(a)!={"asset","version"}:raise ValueError("Invalid asset reference")
            key=(identifier(a["asset"]),identifier(a["version"]))
            if key not in seen:
                for row in library.closure(*key):
                    from .asset_reuse import ALLOWED
                    if row["document"]["provenance"]["license"] not in ALLOWED:warnings.append("Rights review: "+row["asset"])
                seen.add(key)
        words=len(shot["narration"].split())
        if words>shot["frames"]/b["fps"]*3:warnings.append("Narration may exceed duration: "+sid)
    if total!=b["seconds"]*b["fps"]:raise ValueError("Shot frames must match brief duration")
    if not isinstance(plan["claims"],list) or len(plan["claims"])>100:raise ValueError("Invalid claims")
    for c in plan["claims"]:
        if not isinstance(c,dict) or set(c)!={"claim","source","status"} or c["status"] not in ("unverified","sourced"):raise ValueError("Invalid claim")
        string(c["claim"])
        if not isinstance(c["source"],str) or len(c["source"])>2000 or (c["status"]=="sourced" and not c["source"].strip()):raise ValueError("Invalid source")
        warnings.append("Independent factual verification required: "+c["claim"])
    if b["factual_status"]!="fiction" and not plan["claims"]:warnings.append("Factual claim inventory requires review")
    if not isinstance(plan["limitations"],list) or len(plan["limitations"])>100:raise ValueError("Invalid limitations")
    for item in plan["limitations"]:string(item)
    return {"frames":total,"seconds":b["seconds"],"warnings":list(dict.fromkeys(warnings)),"status":"draft"}

def save(root,name,b,plan,expected_head=None):
    b=brief(b);report=validate(root,b,plan)
    doc={"kind":"director-plan","brief":b,"plan":plan,"report":report,"approval":"pending"}
    db=store(root)
    if expected_head is None:return db.create(name,b["mode"],doc)
    previous=db.get(name)
    if previous["project"]["mode"]!=b["mode"]:raise ValueError("Mode cannot change")
    return db.save(name,expected_head,doc)

def approve(root,name,revision,note):
    if not isinstance(note,str) or not note.strip() or len(note)>4000:raise ValueError("Review note required")
    db=store(root);row=db.get(name,revision);doc=row["revision"]["document"]
    if doc["approval"]!="pending":raise ValueError("Expected pending plan")
    report=validate(root,doc["brief"],doc["plan"])
    return db.save(name,revision,{**doc,"report":report,"approval":"approved","review_note":note})

def generate(root,b,provider):
    req=request(root,b)
    result=provider.generate(req)
    validate(root,req["brief"],result)
    return result
