"""Bounded, advisory visual QA for native render sequences."""
import hashlib
import math
import subprocess
import shutil
import os
from pathlib import Path
from .frame_integrity import complete_png

SIZE = 64
PIXELS = SIZE * SIZE

def measure(rgb):
    if len(rgb) != PIXELS * 3:
        raise ValueError("Incomplete RGB sample")
    luminance = [(0.2126*r+0.7152*g+0.0722*b)/255 for r,g,b in zip(rgb[::3],rgb[1::3],rgb[2::3])]
    return {"mean":sum(luminance)/PIXELS,
            "dark":sum(v<0.02 for v in luminance)/PIXELS,
            "bright":sum(v>0.98 for v in luminance)/PIXELS,
            "digest":hashlib.sha256(rgb).hexdigest()}, luminance

def decode(path, ffmpeg="ffmpeg"):
    ffmpeg=ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:raise OSError("FFmpeg not installed")
    source=str(path)
    if os.name=="posix" and str(ffmpeg).lower().endswith(".exe"):
        source=subprocess.check_output(["wslpath","-w",source],text=True,timeout=10).strip()
    return subprocess.run([ffmpeg,"-nostdin","-v","error","-i",source,"-frames:v","1",
                           "-vf",f"scale={SIZE}:{SIZE}","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],
                          check=True,capture_output=True,timeout=30).stdout

def inspect_frames(folder, count, ffmpeg="ffmpeg", *, max_samples=120, decoder=None):
    if not isinstance(count,int) or not 1<=count<=100000 or not 2<=max_samples<=1000:
        raise ValueError("Invalid frame coverage")
    folder=Path(folder)
    issues=[]; metrics=[]; previous=None; previous_delta=None
    sampled={1,count}
    if count<=max_samples: sampled=set(range(1,count+1))
    else: sampled.update(1+round(i*(count-1)/(max_samples-1)) for i in range(max_samples))
    def issue(code,frame,severity="warning",**extra):
        issues.append(dict(code=code,frame=frame,severity=severity,**extra))
    for frame in range(1,count+1):
        path=folder/f"{frame:06d}.png"
        if not complete_png(path):
            issue("invalid_frame",frame,"error")
            previous=None;previous_delta=None
            continue
        if frame not in sampled:continue
        try:
            m,lum=measure((decoder or (lambda p:decode(p,ffmpeg)))(path))
        except (OSError,ValueError,subprocess.SubprocessError):
            issue("frame_decode_failed",frame,"error")
            previous=None;previous_delta=None
            continue
        m["contrast"]=math.sqrt(sum((v-m["mean"])**2 for v in lum)/PIXELS)
        m["frame"]=frame
        metrics.append(m)
        if m["dark"]>.995:issue("near_black_frame",frame)
        elif m["dark"]>.95:issue("low_exposure_candidate",frame)
        if m["bright"]>.95:issue("high_exposure_candidate",frame)
        if previous and frame==previous[0]["frame"]+1:
            old,old_lum=previous
            delta=m["mean"]-old["mean"]
            change=sum(abs(a-b) for a,b in zip(lum,old_lum))/PIXELS
            if m["digest"]==old["digest"]:issue("duplicate_sample_candidate",frame)
            if change>.4:issue("abrupt_image_change",frame,value=change)
            if previous_delta is not None and delta*previous_delta<0 and min(abs(delta),abs(previous_delta))>.12:
                issue("exposure_flicker_candidate",frame)
            previous_delta=delta
        else:previous_delta=None
        previous=m,lum
    return {"version":1,"issues":issues,"metrics":metrics,"expected_frames":count,
            "sampled_frames":len(metrics),"passed":not any(i["severity"]=="error" for i in issues),
            "limitations":["Exposure and motion findings are advisory; intentional darkness, static shots and cuts may be valid.",
                           "All expected PNGs checked; pixel metrics use bounded downsampled frames, not full-resolution analysis.",
                           "Temporal comparisons only across adjacent sampled frames; no automatic visual approval."]}

def inspect_geometry(report):
    issues=[]
    for sample in report.get("temporal_samples",[]):
        objects=[o for o in sample["objects"] if o.get("render_visible")]
        frame=sample["frame"]
        issues.extend(dict(i,frame=frame) for i in sample.get("issues",[]) if i.get("code") in {"degenerate_face","mesh_surface_intersection_candidate","occlusion_candidate"})
        for obj in objects:
            b=obj.get("camera_bounds")
            if not b:continue
            lo,hi=b["min"],b["max"]
            if hi[2]<=0 or hi[0]<0 or lo[0]>1 or hi[1]<0 or lo[1]>1:
                issues.append(dict(code="outside_camera_candidate",severity="info",frame=frame,object=obj["id"]))
            elif lo[2]<=0 or min(lo[:2])<0 or max(hi[:2])>1:
                issues.append(dict(code="partial_framing_candidate",severity="info",frame=frame,object=obj["id"]))
    return issues
