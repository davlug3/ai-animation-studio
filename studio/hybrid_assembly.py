"""Explicit, non-destructive assembly of verified local production job videos."""
import json
import shutil
import subprocess
from pathlib import Path
from .artifact_integrity import artifact,verify
from .job_store import JobStore
from .media_contracts import identifier

def resolve_clip(runtime, project, revision, clip):
    link=runtime.projects.get(project,revision)
    if link["project"]["mode"]!="hybrid":raise ValueError("Hybrid project required")
    native=link["revision"]["document"]["native"]
    job=runtime.jobs.get(identifier(clip["job"]))
    if not job or job["state"]!="complete" or not job["result"]:raise ValueError("Completed job required")
    if (job["project"],job["revision"]) not in ((project,revision),(native["project"],native["revision"])):
        raise ValueError("Clip belongs to a different production revision")
    result=job["result"]
    base=(runtime.root/"production-attempts"/result["output"]).resolve()
    if not base.is_relative_to(runtime.root/"production-attempts"):raise ValueError("Unconfined output")
    relative=clip["path"]
    if Path(relative).suffix.lower()!=".mp4":raise ValueError("MP4 clip required")
    expected=next((a for a in result["manifest"] if a["path"]==relative),None)
    if not expected or artifact(base,relative)!=expected:raise ValueError("Unverified clip")
    return base/relative,expected

def create_assembly(runtime, project, revision, clips):
    if not isinstance(clips,list) or not 1<=len(clips)<=40:raise ValueError("Select 1–40 clips")
    records=[]
    for clip in clips:
        _,expected=resolve_clip(runtime,project,revision,clip)
        records.append({"job":clip["job"],"path":clip["path"],"artifact":expected})
    return runtime.projects.save(project,revision,{**runtime.projects.get(project,revision)["revision"]["document"],"assembly":{"source_revision":revision,"clips":records}})

def execute(runtime,job,cancel):
    from .process_runner import run_bounded
    document=runtime.projects.get(job["project"],job["revision"])["revision"]["document"]
    assembly=document["assembly"]
    output=runtime.root/"production-attempts"/identifier(job["id"])/identifier(job["attempt"])
    if not output.resolve().is_relative_to(runtime.root/"production-attempts"):raise ValueError("Unconfined output")
    output.mkdir(parents=True,exist_ok=False)
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg:raise RuntimeError("FFmpeg required")
    inputs=[]
    for i,clip in enumerate(assembly["clips"]):
        if cancel.is_set():return False
        source,expected=resolve_clip(runtime,job["project"],assembly["source_revision"],clip)
        if expected!=clip["artifact"]:raise ValueError("Changed assembly input")
        local=output/f"input-{i}.mp4"
        shutil.copyfile(source,local)
        if artifact(output,local.name)["sha256"]!=expected["sha256"]:raise ValueError("Changed input during copy")
        inputs.append(local)
    args=[ffmpeg,"-nostdin","-v","error","-y","-filter_complex_threads","1"]
    for path in inputs:args+=["-i",str(path)]
    filters=[]
    for i in range(len(inputs)):
        filters.append(f"[{i}:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,format=yuv420p,setpts=PTS-STARTPTS[v{i}]")
    filters.append("".join(f"[v{i}]" for i in range(len(inputs)))+f"concat=n={len(inputs)}:v=1:a=0[v]")
    target=output/"production.mp4"
    args+=["-filter_complex",";".join(filters),"-map","[v]","-an","-c:v","libx264","-movflags","+faststart",str(target)]
    with (output/"assembly.log").open("w") as log:run_bounded(args,log,cancel,1800)
    if cancel.is_set():return False
    return {"kind":"hybrid-assembly","output":output.relative_to(runtime.root/"production-attempts").as_posix(),"manifest":[artifact(output,target.name)],"approval":"pending"}

def submit(runtime,project,revision):
    doc=runtime.projects.get(project,revision)
    if doc["project"]["mode"]!="hybrid" or not doc["revision"]["document"].get("assembly"):raise ValueError("Assembly revision required")
    return runtime.service.submit(project,revision,[{"id":"assemble","executor":"shared"}])
