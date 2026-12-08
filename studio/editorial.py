"""Immutable frame-based editorial timelines and verified local media sources."""
import json
import math
import shutil
import subprocess
from pathlib import Path
from fractions import Fraction
from .artifact_integrity import artifact
from .asset_library import AssetLibrary
from .asset_reuse import require_license
from .media_contracts import identifier

def resolve(runtime,source):
    if not isinstance(source,dict):raise ValueError("Invalid source")
    if source.get("kind")=="job":
        job=runtime.jobs.get(identifier(source["job"]))
        if not job or job["state"]!="complete" or not job["result"]:raise ValueError("Completed media required")
        result=job["result"]
        root=(runtime.root/"production-attempts"/result["output"]).resolve()
        if not root.is_relative_to(runtime.root/"production-attempts"):raise ValueError("Unconfined media")
        records=result["manifest"]
    elif source.get("kind")=="asset":
        library=AssetLibrary(runtime.root)
        root,row=library.resolve(source["asset"],source["version"])
        library.closure(source["asset"],source["version"])
        require_license(row["document"]["provenance"]["license"])
        records=row["document"]["manifest"]
    else:raise ValueError("Unknown source")
    path=source["path"]
    if Path(path).suffix.lower() not in (".mp4",".wav",".mp3",".m4a",".flac",".ogg"):raise ValueError("Unsupported media")
    record=next((x for x in records if x["path"]==path),None)
    if not record or artifact(root,path)!=record:raise ValueError("Unverified source")
    return root/path,record

def probe(path):
    executable=shutil.which("ffprobe")
    if not executable:raise ValueError("FFprobe required")
    data=json.loads(subprocess.check_output([executable,"-v","error","-show_streams","-show_format","-of","json",str(path)],timeout=30))
    result={}
    for stream in data["streams"]:
        kind=stream["codec_type"]
        if kind not in ("video","audio") or kind in result:continue
        if kind=="video" and stream.get("disposition",{}).get("attached_pic"):continue
        try:
            duration=Fraction(str(stream.get("duration",data["format"]["duration"])))
            if duration>0:result[kind]=float(duration)
        except (ValueError,KeyError,ZeroDivisionError):continue
    return result

def sources(runtime):
    rows=[]
    for job in runtime.jobs.list_jobs(100):
        if job["state"]!="complete" or not job["result"]:continue
        for a in job["result"]["manifest"]:
            if Path(a["path"]).suffix.lower() in (".mp4",".wav"):
                rows.append({"kind":"job","job":job["id"],"path":a["path"],"title":job["project"]+" / "+a["path"]})
    for row in AssetLibrary(runtime.root).list(limit=100):
        if row["kind"] not in ("video","audio"):continue
        for a in row["document"]["manifest"]:
            if Path(a["path"]).suffix.lower() in (".mp4",".wav",".mp3",".m4a",".flac",".ogg"):
                rows.append({"kind":"asset","asset":row["asset"],"version":row["version"],"path":a["path"],"title":row["title"]+" / "+a["path"]})
    return rows[:300]

def inspect(runtime,source):
    path,record=resolve(runtime,source)
    return {"artifact":record,"streams":probe(path)}

def validate(runtime,doc):
    if not isinstance(doc,dict) or not {"fps","resolution","tracks"}<=set(doc) or set(doc)-{"fps","resolution","tracks","captions","preset"}:raise ValueError("Invalid timeline fields")
    fps=doc["fps"];res=doc["resolution"]
    if type(fps) is not int or not 1<=fps<=60:raise ValueError("Invalid fps")
    if not isinstance(res,list) or len(res)!=2 or any(type(x) is not int or not 16<=x<=3840 or x%2 for x in res):raise ValueError("Invalid even resolution")
    tracks=doc["tracks"]
    if not isinstance(tracks,list) or not 1<=len(tracks)<=16:raise ValueError("Invalid tracks")
    seen=set();track_ids=set();pins={};duration=0;count=0;video=False
    for track in tracks:
        if set(track)!={"id","kind","clips"} or track["kind"] not in ("video","audio"):raise ValueError("Invalid track")
        tid=identifier(track["id"])
        if tid in track_ids:raise ValueError("Duplicate track")
        track_ids.add(tid)
        kind=track["kind"];video|=kind=="video"
        if not isinstance(track["clips"],list):raise ValueError("Invalid clips")
        previous=None
        for c in sorted(track["clips"],key=lambda c:c["start"]):
            count+=1
            if count>100:raise ValueError("Maximum 100 clips")
            if not {"id","source","start","in","frames","fade","gain"}<=set(c) or set(c)-{"id","source","start","in","frames","fade","gain","transition"}:raise ValueError("Invalid clip")
            if c.get("transition","fade") not in ("fade","wipeleft","wiperight","slideleft","slideright","dissolve"):raise ValueError("Unsupported transition")
            cid=identifier(c["id"])
            if cid in seen:raise ValueError("Duplicate clip")
            seen.add(cid)
            for key in ("start","in","frames","fade"):
                if type(c[key]) is not int or c[key]<0:raise ValueError("Invalid frame range")
            if c["frames"]<1 or c["fade"]>=c["frames"]:raise ValueError("Invalid duration")
            if type(c["gain"]) not in (int,float) or not math.isfinite(c["gain"]) or not 0<=c["gain"]<=4:raise ValueError("Invalid gain")
            overlap=0 if previous is None else previous["start"]+previous["frames"]-c["start"]
            if c["fade"]:
                if not previous or overlap!=c["fade"] or c["fade"]>=previous["frames"]-previous["fade"]:raise ValueError("Crossfade must match adjacent overlap")
            elif overlap>0:raise ValueError("Overlapping clips need a crossfade")
            previous=c
            source=c["source"]
            key=json.dumps(source,sort_keys=True)
            if key not in pins:pins[key]=inspect(runtime,source)
            info=pins[key]
            if kind not in info["streams"] or c["in"]+c["frames"]>math.floor(info["streams"][kind]*fps+0.00001):raise ValueError("Trim exceeds source stream")
            duration=max(duration,c["start"]+c["frames"])
    if not video or not duration or duration>fps*600:raise ValueError("Video track and 1–600 seconds required")
    if not any(t["kind"]=="video" and t["clips"] for t in tracks):raise ValueError("Video clips required")
    from .editorial_extras import validate_extras
    validate_extras(doc,duration)
    return {"frames":duration,"pins":pins}

def save(runtime,project,doc,expected_head=None):
    report=validate(runtime,doc)
    data={"kind":"editorial","timeline":doc,"report":report}
    if expected_head is None:return runtime.projects.create(project,"hybrid",data)
    row=runtime.projects.get(project)
    if row["revision"]["document"]["kind"]!="editorial":raise ValueError("Editorial project required")
    return runtime.projects.save(project,expected_head,data)

def submit(runtime,project,revision):
    row=runtime.projects.get(project,revision)
    doc=row["revision"]["document"]
    if doc["kind"]!="editorial":raise ValueError("Editorial revision required")
    if validate(runtime,doc["timeline"])!=doc["report"]:raise ValueError("Source changed")
    return runtime.service.submit(project,revision,[{"id":"editorial","executor":"shared"}])
