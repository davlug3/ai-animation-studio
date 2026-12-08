"""FFmpeg editorial compositor: ordered video tracks, explicit audio tracks."""
import json
import shutil
import subprocess
from pathlib import Path
from .artifact_integrity import artifact
from .process_runner import run_bounded
from .media_contracts import identifier
from .editorial import resolve,validate

def execute(runtime,job,cancel):
    doc=runtime.projects.get(job["project"],job["revision"])["revision"]["document"]
    timeline=doc["timeline"];report=validate(runtime,timeline)
    if report!=doc["report"]:raise ValueError("Editorial source changed")
    fps=timeline["fps"];w,h=timeline["resolution"];frames=report["frames"];duration=frames/fps
    out=runtime.root/"production-attempts"/identifier(job["id"])/identifier(job["attempt"])
    if not out.resolve().is_relative_to(runtime.root/"production-attempts"):raise ValueError("Unconfined export")
    out.mkdir(parents=True,exist_ok=False)
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:raise RuntimeError("FFmpeg and FFprobe required")
    args=[ffmpeg,"-nostdin","-v","error","-y","-filter_complex_threads","1"]
    filters=[f"color=c=black:s={w}x{h}:r={fps}:d={duration:.9f},format=yuv420p[base]"]
    index=0;current="base";audio=[]
    for ti,track in enumerate(timeline["tracks"]):
        clips=sorted(track["clips"],key=lambda c:c["start"])
        if not clips:continue
        last=None;end=0
        for c in clips:
            if cancel.is_set():return False
            source,expected=resolve(runtime,c["source"])
            pin=report["pins"][json.dumps(c["source"],sort_keys=True)]["artifact"]
            if expected!=pin:raise ValueError("Source pin changed")
            local=out/f"input-{index}{source.suffix.lower()}"
            shutil.copyfile(source,local)
            if artifact(out,local.name)["sha256"]!=pin["sha256"]:raise ValueError("Copied source changed")
            args+=["-i",str(local)]
            label=f"clip{index}"
            if track["kind"]=="video":
                filters.append(f"[{index}:v]fps={fps},trim=start_frame={c['in']}:end_frame={c['in']+c['frames']},setpts=PTS-STARTPTS,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p,settb=1/{fps}[{label}]")
                # Build each video track independently. Transparent gaps are
                # represented by separately timed segments composited below.
                if c["fade"]:
                    merged=f"merge{index}"
                    filters.append(f"[{last['label']}][{label}]xfade=transition={c.get('transition','fade')}:duration={c['fade']/fps:.9f}:offset={(last['frames']-c['fade'])/fps:.9f}[{merged}]")
                    last["label"]=merged;last["frames"]+=c["frames"]-c["fade"]
                else:
                    if last is not None:
                        shifted=f"shift{ti}_{index}";layer=f"layer{ti}_{index}"
                        filters.append(f"[{last['label']}]setpts=PTS+{last['start']}/({fps}*TB)[{shifted}]")
                        filters.append(f"[{current}][{shifted}]overlay=eof_action=pass:repeatlast=0:enable='gte(n,{last['start']})*lt(n,{last['start']+last['frames']})'[{layer}]")
                        current=layer
                    last={"label":label,"frames":c["frames"],"start":c["start"]}
            else:
                start=c["in"]/fps;length=c["frames"]/fps
                chain=f"[{index}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=start={start:.9f}:duration={length:.9f},asetpts=PTS-STARTPTS,volume={c['gain']}"
                if c["fade"]:chain+=f",afade=t=in:d={c['fade']/fps:.9f}"
                # Incoming and outgoing fades are paired on the same track.
                next_clip=clips[clips.index(c)+1] if clips.index(c)+1<len(clips) else None
                if next_clip and next_clip["fade"]:
                    fade=next_clip["fade"]/fps
                    chain+=f",afade=t=out:st={length-fade:.9f}:d={fade:.9f}"
                chain+=f",adelay={round(c['start']*48000/fps)}S:all=1,apad,atrim=duration={duration:.9f}[{label}]"
                filters.append(chain);audio.append(label)
            index+=1
        if track["kind"]=="video" and last:
            shifted=f"shift{ti}_end";layer=f"layer{ti}_end"
            filters.append(f"[{last['label']}]setpts=PTS+{last['start']}/({fps}*TB)[{shifted}]")
            filters.append(f"[{current}][{shifted}]overlay=eof_action=pass:repeatlast=0:enable='gte(n,{last['start']})*lt(n,{last['start']+last['frames']})'[{layer}]")
            current=layer
    if audio:
        filters.append("".join(f"[{a}]" for a in audio)+f"amix=inputs={len(audio)}:normalize=0,alimiter=limit=0.95:latency=1,atrim=duration={duration:.9f}[audio]")
    target=out/"production.mp4"
    args+=["-filter_complex",";".join(filters),"-map",f"[{current}]"]
    args+=(["-map","[audio]","-c:a","aac"] if audio else ["-an"])
    args+=["-frames:v",str(frames),"-r",str(fps),"-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
    with (out/"editorial.log").open("w") as log:
        run_bounded(args,log,cancel,1800)
    if cancel.is_set():return False
    info=json.loads(subprocess.check_output([ffprobe,"-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=nb_read_frames","-of","json",str(target)],timeout=120))
    if int(info["streams"][0]["nb_read_frames"])!=frames:raise ValueError("Export frame count mismatch")
    (out/"timeline.json").write_text(json.dumps(doc,indent=2))
    manifest=[artifact(out,"production.mp4"),artifact(out,"timeline.json")]
    if timeline.get("captions"):
        from .editorial_extras import srt
        (out/"captions.srt").write_text(srt(timeline),encoding="utf-8")
        manifest.append(artifact(out,"captions.srt"))
    return {"kind":"editorial","output":out.relative_to(runtime.root/"production-attempts").as_posix(),"manifest":manifest,"approval":"pending"}
