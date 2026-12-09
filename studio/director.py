"""Provider-independent orchestration for externally authored production plans.

No model is bundled. An agent supplies a validated project and reviews the
result. Each execution uses a new run directory to preserve prior outputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from .capabilities import describe, require_capabilities
from .spec import load_v2, safe_path
from .production_review import publish_review
from .blender_runtime import command


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def inspect_plan(project):
    project=Path(project).resolve()
    brief=json.loads((project/"brief.json").read_text())
    if not isinstance(brief.get("prompt"),str) or not brief["prompt"].strip():
        raise ValueError("brief requires a natural-language prompt")
    required=brief.get("required_capabilities")
    if not isinstance(required,list) or not all(isinstance(x,str) for x in required):
        raise ValueError("brief requires a list of capabilities")
    require_capabilities(required)
    production=project/"production.json"
    spec, catalog=load_v2(production)
    asset_catalog=safe_path(project,spec["asset_catalog"])
    paths={project/"brief.json",production,asset_catalog}
    for asset in catalog["assets"]:
        if "_source_path" in asset:
            paths.add(Path(asset["_source_path"]))
    for material in catalog["materials"]:
        paths.update(Path(p) for p in material.get("_map_paths",{}).values())
    paths.update(Path(s["_hdri_path"]) for s in spec["scenes"] if "_hdri_path" in s)
    from .asset_provenance import verify_manifest
    external=[p.relative_to(project).as_posix() for p in paths if p not in {project/"brief.json",production,asset_catalog}]
    provenance=verify_manifest(project,external)
    paths.update(safe_path(project,item["path"]) for item in provenance["files"])
    if (project/"provenance.json").is_file():paths.add(project/"provenance.json")
    if (project/"quality.json").is_file():paths.add(project/"quality.json")
    return {
        "provenance":provenance,
        "contract_version":1,
        "authoring_mode":"external_agent",
        "brief":brief,
        "inputs":{p.relative_to(project).as_posix():digest(p) for p in sorted(paths)},
        "scenes":[{"id":s["id"],"instances":len(s["instances"]),"lights":len(s["lights"])} for s in spec["scenes"]],
        "shots":[{"id":s["id"],"scene":s["scene"],"frames":s["frames"]} for s in spec["shots"]],
        "assets":[{"id":a["id"],"kind":a["kind"],"license":a["license"]} for a in catalog["assets"]],
    }


def allocate_run(project, root):
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    number=1
    while True:
        path=root/f"director-{Path(project).name}-run-{number:02d}"
        try:
            path.mkdir()
            return path
        except FileExistsError:
            number+=1


def execute(project, output=None, blender="blender", device="CPU", root="output", previous=None, ffmpeg=None, resume=None):
    project=Path(project).resolve()
    plan=inspect_plan(project)
    comparison=None
    if previous is not None:
        from .production_review import load_comparison
        comparison=load_comparison(previous,plan)
    if resume is not None:
        if output is not None or previous is not None:
            raise ValueError("Resume cannot be combined with output or previous")
        output=Path(resume).resolve()
        saved=json.loads((output/"run.json").read_text())
        if saved.get("status")!="failed" or saved.get("visual_approval")!="pending":
            raise ValueError("Only failed, unapproved runs can resume")
        if saved.get("inputs")!=plan["inputs"] or saved.get("device")!=device:
            raise ValueError("Resume inputs or device changed")
        if saved.get("resume_stage") not in ("post_render","render"):
            raise ValueError("Run has no verified render checkpoint")
        if saved["resume_stage"]=="render":
            for shot in plan["shots"]:
                rel=shot["id"]+"/scene.blend"
                if not (output/rel).is_file() or digest(output/rel)!=saved.get("build_checkpoint",{}).get(rel):
                    raise ValueError("Native scene changed since build checkpoint")
    elif output is None:
        output=allocate_run(project,root)
    else:
        output=Path(output).resolve()
        output.mkdir(parents=True,exist_ok=False)
    manifest=output/"run.json"
    plan.update(status="validated",device=device,visual_approval="pending",output=str(output))
    def save():
        temporary=manifest.with_suffix(".tmp")
        temporary.write_text(json.dumps(plan,indent=2)+"\n")
        temporary.replace(manifest)
    if resume is not None:
        plan["resume_stage"]=saved["resume_stage"]
        plan["render_checkpoint"]=saved.get("render_checkpoint",[])
        plan["build_checkpoint"]=saved.get("build_checkpoint",{})
        if saved.get("pending_comparison"):
            from .production_review import load_comparison
            comparison=load_comparison(Path(saved["pending_comparison"]),plan)
            plan["pending_comparison"]=saved["pending_comparison"]
    if previous is not None:plan["pending_comparison"]=str(Path(previous).resolve())
    save()
    try:
        for action in (("build","render") if resume is None else ("render",) if saved["resume_stage"]=="render" else ()):
            plan["status"]=action
            save()
            subprocess.run([sys.executable,"-m","studio",action,str(project/"production.json"),"--output",str(output),"--blender",blender,"--device",device],check=True)
            if action=="build":
                checkpoint={}
                for shot in plan["shots"]:
                    rel=shot["id"]+"/scene.blend";path=output/rel
                    if not path.is_file() or not path.stat().st_size:raise ValueError("Missing native scene: "+rel)
                    checkpoint[rel]=digest(path)
                plan["build_checkpoint"]=checkpoint
                plan["resume_stage"]="render"
                save()
        if inspect_plan(project)["inputs"]!=plan["inputs"]:
            raise ValueError("project inputs changed during execution")
        from .frame_integrity import complete_png
        artifacts=[]
        for shot in plan["shots"]:
            folder=output/shot["id"]
            paths=[folder/"scene.blend"]+[folder/f"{frame:06d}.png" for frame in range(1,shot["frames"]+1)]
            for path in paths:
                if not path.is_file() or not path.stat().st_size:
                    raise ValueError(f"missing or empty artifact: {path}")
                if path.suffix==".png" and not complete_png(path):
                    raise ValueError(f"Invalid rendered PNG: {path}")
                artifacts.append({"path":path.relative_to(output).as_posix(),"bytes":path.stat().st_size})
        checkpoint=[dict(a,sha256=digest(output/a["path"])) for a in artifacts]
        if resume is not None and saved["resume_stage"]=="post_render" and checkpoint!=saved.get("render_checkpoint"):
            raise ValueError("Rendered artifacts changed since checkpoint")
        plan["render_checkpoint"]=checkpoint
        plan["resume_stage"]="post_render"
        save()
        from .video_preview import encode_preview
        fps=load_v2(project/"production.json")[0]["fps"]
        for shot in plan["shots"]:
            if shot["frames"]>1:
                video=encode_preview(output/shot["id"],fps,shot["frames"],ffmpeg)
                artifacts.append({"path":video.relative_to(output).as_posix(),"bytes":video.stat().st_size})
        plan["status"]="inspection"
        save()
        inspections=[]
        inspector=Path(__file__).with_name("scene_inspector.py").resolve()
        for shot in plan["shots"]:
            folder=output/shot["id"]
            report=folder/"inspection.json"
            subprocess.run(command(blender,["-b","--disable-autoexec",str(folder/"scene.blend"),"--python-exit-code","1","--python",str(inspector),"--",str(report)],[inspector.parent.parent,output]),check=True)
            mesh=folder/"workspace-mesh.json"
            subprocess.run(command(blender,["-b","--disable-autoexec",str(folder/"scene.blend"),"--python-exit-code","1","--python",str(Path(__file__).with_name("export_workspace_mesh.py").resolve()),"--",str(mesh)],[inspector.parent.parent,output]),check=True,timeout=120)
            artifacts.append({"path":mesh.relative_to(output).as_posix(),"bytes":mesh.stat().st_size})
            result=json.loads(report.read_text())
            inspections.append({"shot":shot["id"],"path":report.relative_to(output).as_posix(),"structural_pass":result["structural_pass"],"issues":result["issues"]})
        plan["inspections"]=inspections
        if not all(item["structural_pass"] for item in inspections):
            raise ValueError("structural scene inspection failed; see inspection reports")
        policy_path=project/"quality.json"
        if policy_path.is_file():
            policy=json.loads(policy_path.read_text())
            if policy.get("version")!=1 or not isinstance(policy.get("shots"),dict):
                raise ValueError("Invalid quality policy")
            known={s["id"] for s in plan["shots"]}
            if not set(policy["shots"])<=known:
                raise ValueError("Unknown quality shot")
            if policy.get("require_provenance") and plan["provenance"]["status"]!="verified":
                raise ValueError("Required provenance missing")
            plan["quality"]=[]
            for sid,cfg in policy["shots"].items():
                folder=output/sid
                local=folder/"quality-policy.json"
                local.write_text(json.dumps(cfg))
                report=folder/"quality.json"
                subprocess.run(command(blender,["-b","--disable-autoexec",str(folder/"scene.blend"),"--python-exit-code","1","--python",str(Path(__file__).with_name("native_quality.py").resolve()),"--",str(local),str(report)],[inspector.parent.parent,output]),check=True)
                result=json.loads(report.read_text())
                plan["quality"].append({"shot":sid,"path":report.relative_to(output).as_posix(),"passed":result["passed"],"frames":result["frames"],"collision_candidates":len(result["collision_candidates"])})
            if not all(r["passed"] for r in plan["quality"]):
                raise ValueError("Production quality gate failed")
        from .visual_quality import inspect_frames, inspect_geometry
        plan["visual_quality"]=[]
        for shot in plan["shots"]:
            folder=output/shot["id"]
            qa=inspect_frames(folder,shot["frames"],ffmpeg)
            qa["issues"].extend(inspect_geometry(json.loads((folder/"inspection.json").read_text())))
            report=folder/"visual-quality.json"
            report.write_text(json.dumps(qa,indent=2,allow_nan=False)+"\n")
            artifacts.append({"path":report.relative_to(output).as_posix(),"bytes":report.stat().st_size})
            plan["visual_quality"].append({"shot":shot["id"],"path":report.relative_to(output).as_posix(),"passed":qa["passed"],"issues":len(qa["issues"])})
        if not all(r["passed"] for r in plan["visual_quality"]):
            raise ValueError("Render integrity QA failed")
        plan.update(status="ready_for_review",artifacts=artifacts)
        if comparison is not None:
            from .production_review import attach_comparison
            plan["comparison"]=attach_comparison(output,comparison)
        plan["review"]=publish_review(output,plan)
        plan.pop("resume_stage",None)
        plan.pop("pending_comparison",None)
        save()
        return plan
    except Exception as exc:
        plan.update(status="failed",error=str(exc))
        save()
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("contract")
    p=sub.add_parser("inspect")
    p.add_argument("project",type=Path)
    p=sub.add_parser("execute")
    p.add_argument("project",type=Path)
    p.add_argument("--output",type=Path,help="Explicit fresh output directory; otherwise allocate a numbered run")
    p.add_argument("--root",type=Path,default=Path("output"))
    p.add_argument("--ffmpeg",help="FFmpeg binary for animated previews")
    p.add_argument("--previous",type=Path,help="Completed baseline run for comparison")
    p.add_argument("--resume",type=Path,help="Resume a failed render or post-render run with unchanged inputs")
    p.add_argument("--blender",default="blender")
    p.add_argument("--device",choices=["CPU","CUDA","OPTIX"],default="CPU")
    p=sub.add_parser("revise")
    p.add_argument("project",type=Path)
    p.add_argument("request",type=Path)
    p.add_argument("--destination",type=Path,required=True)
    args=parser.parse_args()
    if args.action=="contract":
        result={"workflow":["author brief.json, assets and production.json","inspect","execute","review","revise in a new run"],"authoring_mode":"external_agent","registry":describe()}
    elif args.action=="inspect":
        result=inspect_plan(args.project)
    elif args.action=="revise":
        from .revision import revise
        path=revise(args.project,args.destination,json.loads(args.request.read_text()))
        result={"project":str(path),"plan":inspect_plan(path)}
    else:
        try:
            result=execute(args.project,args.output,args.blender,args.device,args.root,args.previous,args.ffmpeg,args.resume)
        except FileExistsError as exc:
            parser.exit(2,f"Output already exists: {exc.filename}. Omit --output to allocate a new run.\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
