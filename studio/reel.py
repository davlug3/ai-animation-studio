"""Prompt-to-finished-reel (faceless explainer, constrained template)."""
from __future__ import annotations
import json, re, subprocess, shutil
from pathlib import Path
from .director import execute
from .providers import create_provider, ProviderError

PROFILES = {
    "draft": {"resolution":[360,640], "fps":24, "samples":8, "denoise":False},
    "preview": {"resolution":[360,640], "fps":30, "samples":16, "denoise":False},
    "final": {"resolution":[1080,1920], "fps":30, "samples":64, "denoise":True},
}

def plan_script(prompt: str, max_seconds: float = 30.0) -> dict:
    raw = " ".join(prompt.replace("\n"," ").split()).strip()
    if not raw: raise ValueError("prompt required")
    parts = re.split(r'[.!?]\s+|;\s+|\n+', raw)
    parts = [p.strip(" -•") for p in parts if p.strip()]
    hook = parts[0][:42] if parts else raw[:42]
    points = parts[1:4] if len(parts) > 1 else [raw[:48], "Keep it simple", "Make it visual"]
    defaults = ["Keep it simple","Make it visual","Take action now"]
    while len(points) < 3: points.append(defaults[len(points)])
    points = [p[:48] for p in points[:3]]
    cta = parts[4][:36] if len(parts) > 4 else "Follow for more"
    # scale to max_seconds (default 14s, cap 30s for Reels)
    base = [2.5,3.0,3.0,3.0,2.5]
    target = min(max_seconds, 30.0)
    if target < sum(base):
        scale = target/sum(base)
        base = [max(1.0, round(x*scale,2)) for x in base]
    beats = [
        {"id":"hook","role":"hook","on_screen":hook,"vo":hook,"seconds":base[0]},
        {"id":"p1","role":"point","on_screen":points[0],"vo":points[0],"seconds":base[1]},
        {"id":"p2","role":"point","on_screen":points[1],"vo":points[1],"seconds":base[2]},
        {"id":"p3","role":"point","on_screen":points[2],"vo":points[2],"seconds":base[3]},
        {"id":"cta","role":"cta","on_screen":cta,"vo":cta,"seconds":base[4]},
    ]
    return {"schema_version":"0.1","mode":"template-nonfiction-unverified","prompt":raw,"title":hook[:48],"beats":beats,"total_seconds":sum(b["seconds"] for b in beats)}

SCRIPT_SCHEMA_HINT = {
    "schema_version":"0.1","mode":"template-nonfiction-unverified","prompt":"...","title":"...",
    "beats":[{"id":"hook","role":"hook","on_screen":"<=42 chars","vo":"short","seconds":2.5},
             {"id":"p1","role":"point","on_screen":"<=48 chars","vo":"short","seconds":3.0},
             {"id":"p2","role":"point","on_screen":"<=48 chars","vo":"short","seconds":3.0},
             {"id":"p3","role":"point","on_screen":"<=48 chars","vo":"short","seconds":3.0},
             {"id":"cta","role":"cta","on_screen":"<=36 chars","vo":"short","seconds":2.5}],
    "total_seconds":14.0
}

def normalize_script(data: dict, prompt: str, max_seconds: float = 30.0) -> dict:
    if not isinstance(data, dict): raise ValueError("script must be object")
    beats = data.get("beats")
    if not isinstance(beats, list) or len(beats) != 5: raise ValueError("script.beats must have 5 items")
    want = [("hook","hook"),("p1","point"),("p2","point"),("p3","point"),("cta","cta")]
    out=[]
    for (want_id, want_role), b in zip(want, beats):
        if not isinstance(b, dict): raise ValueError("beat must be object")
        on_screen = str(b.get("on_screen") or b.get("text") or "").strip()
        vo = str(b.get("vo") or on_screen).strip()
        if not on_screen: raise ValueError(f"beat {want_id} missing on_screen")
        sec = float(b.get("seconds") or 3.0)
        sec = max(1.0, min(8.0, sec))
        out.append({"id":want_id,"role":want_role,"on_screen":on_screen[:48],"vo":vo[:180],"seconds":sec})
    total = sum(b["seconds"] for b in out)
    cap = min(max_seconds, 30.0)
    if total > cap:
        scale = cap/total
        for b in out: b["seconds"] = max(1.0, round(b["seconds"]*scale,2))
        total = sum(b["seconds"] for b in out)
    title = str(data.get("title") or out[0]["on_screen"])[:48]
    return {"schema_version":"0.1","mode":"template-nonfiction-unverified","prompt":prompt,"title":title,"beats":out,"total_seconds":round(total,2)}

def plan_script_llm(prompt: str, provider, max_seconds: float = 30.0) -> dict:
    request = {
        "task": "faceless_explainer_script",
        "constraints": {"max_seconds": min(max_seconds,30.0), "beats":5, "roles":["hook","point","point","point","cta"], "no_factual_claims_without_source": True},
        "output_schema": SCRIPT_SCHEMA_HINT,
        "prompt": prompt,
    }
    data = provider.generate(request)
    return normalize_script(data, prompt=prompt, max_seconds=max_seconds)

def _text_asset(asset_id, value, size=0.14, extrude=0.02, material="white"):
    return {"id":asset_id,"kind":"procedural","license":"original","parts":[
        {"id":"body","primitive":"text","material":material,"transform":{"location":[0,0,0],"scale":[1,1,1]},
         "text":{"value":value,"size":size,"extrude":extrude,"align_x":"CENTER","align_y":"CENTER"}}
    ]}

def compile_reel(script: dict, profile_name="preview") -> tuple[dict, dict, dict]:
    profile = PROFILES[profile_name]
    fps = profile["fps"]; res = profile["resolution"]; beats = script["beats"]
    materials = [
        {"id":"bg","base_color":[0.04,0.05,0.09],"metallic":0.0,"roughness":0.9},
        {"id":"panel","base_color":[0.10,0.12,0.18],"metallic":0.0,"roughness":0.6},
        {"id":"accent","base_color":[0.18,0.72,1.0],"metallic":0.05,"roughness":0.25},
        {"id":"accent2","base_color":[0.35,1.0,0.72],"metallic":0.05,"roughness":0.25},
        {"id":"white","base_color":[0.95,0.96,0.98],"metallic":0.0,"roughness":0.4},
        {"id":"muted","base_color":[0.62,0.68,0.76],"metallic":0.0,"roughness":0.5},
    ]
    assets=[
        {"id":"bg_plane","kind":"procedural","license":"original","parts":[{"id":"body","primitive":"cube","material":"bg","transform":{"location":[0,0,0],"scale":[1.2,0.02,2.2]}}]},
        {"id":"accent_bar","kind":"procedural","license":"original","parts":[{"id":"body","primitive":"cube","material":"accent","transform":{"location":[0,0,0],"scale":[0.55,0.03,0.05]}}]},
        {"id":"panel_card","kind":"procedural","license":"original","parts":[{"id":"body","primitive":"cube","material":"panel","transform":{"location":[0,0,0],"scale":[0.9,0.03,0.32]}}]},
        {"id":"progress","kind":"procedural","license":"original","parts":[{"id":"body","primitive":"cube","material":"accent2","transform":{"location":[0,0,0],"scale":[0.02,0.03,0.02]}}]},
    ]
    for b in beats:
        mat = "accent" if b["role"]=="hook" else "accent2" if b["role"]=="cta" else "white"
        size = 0.16 if b["role"] in ("hook","cta") else 0.12
        assets.append(_text_asset(f"txt_{b['id']}", b["on_screen"], size=size, extrude=0.025, material=mat))
        assets.append(_text_asset(f"role_{b['id']}", b["role"].upper(), size=0.06, extrude=0.01, material="muted"))
    instances=[
        {"id":"bg","asset":"bg_plane","transform":{"location":[0,0.2,0],"rotation_deg":[90,0,0]}},
        {"id":"bar","asset":"accent_bar","transform":{"location":[0,-0.05,1.25]}},
        {"id":"panel","asset":"panel_card","transform":{"location":[0,-0.02,0.0]}},
        {"id":"progress","asset":"progress","transform":{"location":[-0.85,-0.05,-1.35]}},
    ]
    for b in beats:
        instances.append({"id":f"t_{b['id']}","asset":f"txt_{b['id']}","transform":{"location":[0,-0.08,3.0]}})
        instances.append({"id":f"r_{b['id']}","asset":f"role_{b['id']}","transform":{"location":[0,-0.08,3.2]}})
    shots=[]; frame_cursor=1
    total_frames=sum(max(1,int(round(b["seconds"]*fps))) for b in beats)
    for b in beats:
        frames=max(1,int(round(b["seconds"]*fps)))
        anim=[]
        for ob in beats:
            show = ob["id"]==b["id"]
            y = 0.25 if show else 3.0
            yr = 0.55 if show else 3.2
            anim.append({"instance":f"t_{ob['id']}","keys":[{"frame":1,"location":[0,-0.08,y],"scale":[1,1,1]},{"frame":frames,"location":[0,-0.08,y],"scale":[1,1,1]}]})
            anim.append({"instance":f"r_{ob['id']}","keys":[{"frame":1,"location":[0,-0.08,yr]},{"frame":frames,"location":[0,-0.08,yr]}]})
        start_prog = 0.85*((frame_cursor-1)/max(1,total_frames))
        end_prog = 0.85*((frame_cursor-1+frames)/max(1,total_frames))
        anim.append({"instance":"progress","keys":[
            {"frame":1,"location":[-0.85 + 1.7*((frame_cursor-1)/max(1,total_frames)),-0.05,-1.35],"scale":[max(0.02,start_prog),1,1]},
            {"frame":frames,"location":[-0.85 + 1.7*((frame_cursor-1+frames)/max(1,total_frames)),-0.05,-1.35],"scale":[max(0.02,end_prog),1,1]},
        ]})
        anim.append({"instance":"panel","keys":[{"frame":1,"location":[0,-0.02,0.0],"scale":[0.96,1,0.96]},{"frame":min(10,frames),"location":[0,-0.02,0.0],"scale":[1,1,1]},{"frame":frames,"location":[0,-0.02,0.0],"scale":[1,1,1]}]})
        shots.append({"id":f"beat_{b['id']}","scene":"main","frames":frames,
            "camera":{"lens_mm":35,"keys":[{"frame":1,"location":[0,-3.0,0.0],"target":[0,0,0.0]},{"frame":frames,"location":[0,-2.85,0.0],"target":[0,0,0.0]}]},
            "animation":anim})
        frame_cursor += frames
    production={"schema_version":2,"fps":fps,"resolution":res,"asset_catalog":"assets.json","render":{"samples":profile["samples"],"denoise":profile["denoise"]},
        "scenes":[{"id":"main","instances":instances,"world_strength":0.2,"lights":[
            {"id":"key","location":[0.8,-2.0,1.2],"target":[0,0,0.2],"power_w":140,"size_m":0.8,"color":[1,0.98,0.95]},
            {"id":"fill","location":[-1.0,-1.5,0.4],"target":[0,0,0],"power_w":45,"size_m":1.0,"color":[0.7,0.85,1.0]}
        ]}],"shots":shots}
    brief={"prompt":script["prompt"],"required_capabilities":["geometry.primitives","geometry.text","materials.principled","lighting.area","lighting.world_strength","camera.perspective","animation.transforms","render.cycles"]}
    return brief, {"schema_version":2,"materials":materials,"assets":assets}, production

def write_srt(script: dict, path: Path):
    t=0.0; lines=[]
    def fmt(s):
        h=int(s//3600); m=int((s%3600)//60); sec=int(s%60); ms=int(round((s-int(s))*1000))
        if ms>=1000: sec+=1; ms-=1000
        if sec>=60: m+=1; sec-=60
        if m>=60: h+=1; m-=60
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"
    for i,b in enumerate(script["beats"],1):
        start=t; end=t+float(b["seconds"]); t=end
        lines += [str(i), f"{fmt(start)} --> {fmt(end)}", b["vo"].strip(), ""]
    path.write_text("\n".join(lines))

def burn_captions(master: Path, srt: Path, out: Path, ffmpeg="ffmpeg"):
    # Burn captions; if subtitle filter fails, keep master as-is.
    if not shutil.which(ffmpeg) and not Path(ffmpeg).exists(): return False
    cmd=[ffmpeg,"-v","error","-y","-i",str(master),"-vf",f"subtitles={srt}:fontsdir=/system/fonts:force_style='FontName=Droid Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=30,Alignment=2'", "-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    return r.returncode==0 and out.exists() and out.stat().st_size>0

def qa_report(out: Path, script: dict, profile: str) -> dict:
    run_path=out/"render"/"run.json"
    run=json.loads(run_path.read_text()) if run_path.exists() else {}
    master=out/"production.mp4"
    ffprobe=shutil.which("ffprobe")
    probe={}
    if ffprobe and master.exists():
        try:
            probe=json.loads(subprocess.check_output([ffprobe,"-v","error","-show_entries","stream=codec_name,width,height,nb_frames,r_frame_rate,duration","-of","json",str(master)],text=True))
        except Exception as e: probe={"error":str(e)}
    audio_present=any((out/"audio").glob("*")) if (out/"audio").exists() else False
    # basic text-fit heuristic (not a render measurement)
    text_warnings=[]
    for b in script.get("beats",[]):
        t=b.get("on_screen","")
        if len(t) > 42: text_warnings.append(f"{b['id']}: on_screen long ({len(t)} chars) may overflow")
        if len(t.split()) > 8: text_warnings.append(f"{b['id']}: many words ({len(t.split())}) for reel text")
    qa={
        "status":"ok" if run.get("status")=="ready_for_review" else "failed",
        "visual_approval":"pending",
        "profile":profile,
        "planner": script.get("_planner","heuristic"),
        "duration_seconds":script["total_seconds"],
        "shots":len(run.get("shots",[])),
        "has_captions":(out/"captions.srt").exists(),
        "has_master":master.exists(),
        "has_captioned_master":(out/"production.captioned.mp4").exists(),
        "audio":"present" if audio_present else "missing",
        "text_warnings": text_warnings,
        "ffprobe":probe,
        "ready_to_publish": False,
        "notes":["Silent captioned reel unless TTS/audio is provided.","Visual review required.","Nonfiction claims are unverified by default.","Text fit is heuristic only; no rendered safe-area measurement."]
    }
    (out/"qa_report.json").write_text(json.dumps(qa,indent=2))
    return qa

def build_reel(prompt: str, out: Path, profile="preview", blender="blender", device="CPU", ffmpeg_bin="ffmpeg", max_seconds: float = 30.0, provider_kind=None, model=None, base_url=None):
    out=Path(out)
    if out.exists(): raise FileExistsError(f"Output exists: {out}")
    project=out/"project"; project.mkdir(parents=True)
    planner="heuristic"
    if provider_kind and model:
        try:
            provider=create_provider(provider_kind, model, base_url=base_url)
            script=plan_script_llm(prompt, provider, max_seconds=max_seconds)
            planner=f"{provider_kind}:{model}"
        except Exception:
            script=plan_script(prompt, max_seconds=max_seconds)
            planner="heuristic-fallback"
    else:
        script=plan_script(prompt, max_seconds=max_seconds)
    brief, assets, production = compile_reel(script, profile)
    (project/"brief.json").write_text(json.dumps(brief,indent=2))
    (project/"assets.json").write_text(json.dumps(assets,indent=2))
    (project/"production.json").write_text(json.dumps(production,indent=2))
    script["_planner"]=planner
    (project/"script.json").write_text(json.dumps(script,indent=2))
    render_dir=out/"render"
    execute(project, render_dir, blender=blender, device=device, ffmpeg=ffmpeg_bin)
    # assemble directly with ffmpeg (no copy)
    ffmpeg = ffmpeg_bin or shutil.which("ffmpeg") or "ffmpeg"
    clips = [render_dir/shot["id"]/"%06d.png" for shot in production["shots"]]
    # concat by rendering list
    list_path=out/"concat.txt"
    parts=[]
    for shot in production["shots"]:
        # make per-shot temp from frames
        part=out/f"{shot['id']}.mp4"
        subprocess.run([ffmpeg,"-v","error","-y","-framerate",str(production['fps']),"-i",str(render_dir/shot['id']/"%06d.png"),"-frames:v",str(shot['frames']),"-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(part)],check=True)
        parts.append(part)
    with list_path.open("w") as f:
        for p in parts: f.write(f"file '{p.name}'\n")
    master=out/"production.mp4"
    subprocess.run([ffmpeg,"-v","error","-y","-f","concat","-safe","0","-i",str(list_path),"-c","copy","-movflags","+faststart",str(master)],check=True)
    for p in parts: p.unlink(missing_ok=True)
    list_path.unlink(missing_ok=True)
    write_srt(script, out/"captions.srt")
    burn_captions(master, out/"captions.srt", out/"production.captioned.mp4", ffmpeg=ffmpeg)
    qa=qa_report(out, script, profile)
    return {"out":str(out), "script":script, "qa":qa, "master":str(master)}

def main():
    import argparse
    ap=argparse.ArgumentParser(prog="studio.reel")
    sub=ap.add_subparsers(dest="cmd", required=True)
    b=sub.add_parser("build", help="Build a finished reel from a prompt")
    b.add_argument("--prompt", required=True)
    b.add_argument("--output", required=True)
    b.add_argument("--profile", choices=sorted(PROFILES), default="preview")
    b.add_argument("--blender", default="blender")
    b.add_argument("--device", default="CPU")
    b.add_argument("--ffmpeg", default="ffmpeg")
    b.add_argument("--max-seconds", type=float, default=30.0)
    b.add_argument("--provider", default=None, help="Optional LLM provider (ollama|openai-compatible) for script planning")
    b.add_argument("--model", default=None, help="Model name when --provider is set")
    b.add_argument("--base-url", default=None, help="Provider base URL")
    args=ap.parse_args()
    if args.cmd=="build":
        result=build_reel(args.prompt, Path(args.output), profile=args.profile, blender=args.blender, device=args.device, ffmpeg_bin=args.ffmpeg, max_seconds=args.max_seconds, provider_kind=args.provider, model=args.model, base_url=args.base_url)
        print(json.dumps(result["qa"], indent=2))

if __name__=="__main__":
    main()
