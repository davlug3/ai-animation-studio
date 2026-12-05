"""Non-destructive editing of completed production runs."""
import json, math, re, shutil, subprocess
from pathlib import Path

def load_run(root,ident):
    if not isinstance(ident,str) or not re.fullmatch(r"(?:runs/[a-f0-9]{32}/)?director-[a-zA-Z0-9_-]+-run-[0-9]+",ident):raise ValueError("Invalid production run")
    path=(Path(root)/ident).resolve()
    if not path.is_relative_to(Path(root).resolve()):raise ValueError("Invalid production path")
    run=json.loads((path/"run.json").read_text())
    if run["status"]!="ready_for_review":raise ValueError("Production has not finished rendering")
    return path,run

def validate(root,data):
    path,run=load_run(root,data["run"])
    sources={s["id"]:s for s in run["shots"]}
    clips=data["clips"]
    if not isinstance(clips,list) or not 1<=len(clips)<=100:raise ValueError("Choose 1–100 clips")
    clean=[]
    for c in clips:
        shot=sources.get(c["shot"])
        if not shot:raise ValueError("Unknown shot")
        start,end=c["start"],c["end"]
        if type(start) is not int or type(end) is not int or not 1<=start<=end<=shot["frames"]:raise ValueError("Trim must be within rendered frame range")
        transition=c.get("transition",0)
        if type(transition) is not int or not 0<=transition<end-start+1:raise ValueError("Invalid transition duration")
        if not clean and transition:raise ValueError("First clip cannot have an incoming transition")
        if clean and transition>=clean[-1]["end"]-clean[-1]["start"]+1-clean[-1]["transition"]:raise ValueError("Transition overlaps previous transition")
        for f in range(start,end+1):
            if not (path/c["shot"]/f"{f:06d}.png").is_file():raise ValueError("Rendered frame missing")
        clean.append(dict(shot=c["shot"],start=start,end=end,transition=transition))
    fps=data["fps"]
    if type(fps) is not int or not 1<=fps<=120:raise ValueError("Invalid frame rate")
    audio=[]
    for a in data.get("audio",[]):
        name=a["file"]
        if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_.-]+",name) or name in (".",".."):raise ValueError("Invalid audio file")
        source=(Path(root)/"audio"/name).resolve()
        if not source.is_relative_to((Path(root)/"audio").resolve()) or not source.is_file():raise ValueError("Audio file unavailable")
        start,gain=a.get("start",0),a.get("gain",1)
        if not all(type(v) in (int,float) and math.isfinite(v) for v in (start,gain)) or not 0<=start<=3600 or not 0<=gain<=4:raise ValueError("Invalid audio offset or volume")
        audio.append(dict(file=name,start=start,gain=gain))
    if len(audio)>16:raise ValueError("Maximum 16 audio tracks")
    return path,dict(run=data["run"],clips=clean,fps=fps,audio=audio)

def assemble(root,config,dest):
    root=Path(root).resolve();dest=Path(dest).resolve()
    path,c=validate(root,config);fps=c["fps"]
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:raise RuntimeError("FFmpeg and FFprobe are required")
    args=[ffmpeg,"-v","error","-nostdin","-y","-filter_complex_threads","1"]
    filters=[]
    total=0
    for i,clip in enumerate(c["clips"]):
        n=clip["end"]-clip["start"]+1
        args+=["-framerate",str(fps),"-start_number",str(clip["start"]),"-i",str(path/clip["shot"]/"%06d.png")]
        filters.append(f"[{i}:v]trim=end_frame={n},setpts=PTS-STARTPTS,pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p,setsar=1,settb=1/{fps}[v{i}]")
        if not i:current="v0";total=n;continue
        transition=clip["transition"];label=f"mix{i}"
        if transition:
            filters.append(f"[{current}][v{i}]xfade=transition=fade:duration={transition/fps:.9f}:offset={(total-transition)/fps:.9f}[{label}]")
        else:filters.append(f"[{current}][v{i}]concat=n=2:v=1:a=0[{label}]")
        current=label;total+=n-transition
    duration=total/fps
    for i,a in enumerate(c["audio"]):
        args+=["-i",str(root/"audio"/a["file"])]
        filters.append(f"[{len(c['clips'])+i}:a]aresample=48000,volume={a['gain']},adelay={round(a['start']*1000)}:all=1,apad,atrim=duration={duration:.9f}[a{i}]")
    if c["audio"]:filters.append("".join(f"[a{i}]" for i in range(len(c["audio"])))+f"amix=inputs={len(c['audio'])}:normalize=0,alimiter=limit=0.95,atrim=duration={duration:.9f}[audio]")
    dest.mkdir(parents=True,exist_ok=True)
    target=dest/"production.mp4";partial=dest/"production.partial.mp4"
    try:
        args+=["-filter_complex",";".join(filters),"-map",f"[{current}]"]
        if c["audio"]:args+=["-map","[audio]","-c:a","aac","-b:a","192k"]
        else:args+=["-an"]
        args+=["-frames:v",str(total),"-r",str(fps),"-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(partial)]
        subprocess.run(args,check=True,timeout=1800)
        report=json.loads(subprocess.check_output([ffprobe,"-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=nb_read_frames,codec_name","-of","json",str(partial)],text=True))
        if int(report["streams"][0]["nb_read_frames"])!=total:raise ValueError("Export frame count does not match timeline")
        partial.replace(target)
        (dest/"assembly.json").write_text(json.dumps(dict(c,frames=total,duration=duration),indent=2))
        return target
    finally:partial.unlink(missing_ok=True)

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("root");p.add_argument("config");p.add_argument("dest");a=p.parse_args()
    print(assemble(a.root,json.loads(Path(a.config).read_text()),a.dest))
