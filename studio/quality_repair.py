"""Deterministic, reviewable corrections bound to verified baseline evidence."""
import copy
import json
import math
from urllib.parse import urlencode
from .artifact_integrity import fingerprint
from .job_api import resolve_review_artifact
from .workspace_api import document, revise

def read_report(runtime, job, shot):
    from .media_contracts import identifier
    identifier(shot)
    path=resolve_review_artifact("/?"+urlencode({"id":job,"path":shot+"/visual-quality.json"}),runtime.root)
    return json.loads(path.read_text())

def propose(runtime, job, shot):
    report=read_report(runtime,job,shot)
    row=runtime.jobs.get(job)
    spec=document(runtime,row["project"],row["revision"])["spec"]
    target=next(s for s in spec["shots"] if s["id"]==shot)
    scene=next(s for s in spec["scenes"] if s["id"]==target["scene"])
    codes={i["code"] for i in report["issues"]}
    low=bool(codes & {"near_black_frame","low_exposure_candidate"})
    high="high_exposure_candidate" in codes
    changes=[]
    if low != high:
        factor=1.25 if low else .8
        for light in scene["lights"]:
            old=light["power_w"]
            new=round(old*factor,6)
            if math.isfinite(new) and new!=old:
                changes.append({"scene":scene["id"],"light":light["id"],"field":"power_w","before":old,"after":new})
    result={"version":1,"job":job,"shot":shot,"project":row["project"],"revision":row["revision"],
            "affected_shots":[s["id"] for s in spec["shots"] if s["scene"]==scene["id"]],
            "changes":changes,"reason":"Bounded exposure trial; review artistic intent before applying.",
            "limitations":["No automatic geometry or animation edits.","Lighting edits affect all shots sharing this scene.","No guaranteed improvement; compare a new render."]}
    result["token"]=fingerprint([],{},result)
    return result

def apply(runtime, job, shot, token):
    proposal=propose(runtime,job,shot)
    if token!=proposal["token"] or not proposal["changes"]:
        raise ValueError("Stale or empty corrective proposal")
    spec=copy.deepcopy(document(runtime,proposal["project"],proposal["revision"])["spec"])
    for change in proposal["changes"]:
        scene=next(s for s in spec["scenes"] if s["id"]==change["scene"])
        light=next(l for l in scene["lights"] if l["id"]==change["light"])
        if light["power_w"]!=change["before"]:raise ValueError("Correction baseline changed")
        light["power_w"]=change["after"]
    return revise(runtime,proposal["project"],proposal["revision"],spec)

def compare(runtime, baseline, candidate, shot):
    a,b=runtime.jobs.get(baseline),runtime.jobs.get(candidate)
    if not a or not b or a["project"]!=b["project"]:raise ValueError("Expected same project")
    doc=runtime.projects.get(b["project"],b["revision"])
    if doc["revision"]["parent"]!=a["revision"]:raise ValueError("Expected direct corrective revision")
    old,new=read_report(runtime,baseline,shot),read_report(runtime,candidate,shot)
    if old["expected_frames"]!=new["expected_frames"]:raise ValueError("Frame counts differ")
    am={m["frame"]:m for m in old["metrics"]}
    bm={m["frame"]:m for m in new["metrics"]}
    rows=[]
    for f in sorted(am.keys() & bm.keys()):
        rows.append({"frame":f,"before":{k:am[f][k] for k in ("mean","dark","bright","contrast")},"after":{k:bm[f][k] for k in ("mean","dark","bright","contrast")}})
    return {"baseline":baseline,"candidate":candidate,"shot":shot,"frames":rows,
            "before_issues":len(old["issues"]),"after_issues":len(new["issues"]),
            "limitations":["Matching frame indices only; changes in composition or render settings can affect measurements.","Visual approval remains manual."]}
