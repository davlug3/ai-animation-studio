"""Bounded waveform analysis, captions and export presets."""
import array
import shutil
import subprocess
import sys

PRESETS={"custom":None,"landscape-1080":[1920,1080],"vertical-1080":[1080,1920],"square-1080":[1080,1080],"preview-720":[1280,720]}

def validate_extras(doc,frames):
    preset=doc.get("preset","custom")
    if preset not in PRESETS or (PRESETS[preset] and doc["resolution"]!=PRESETS[preset]):
        raise ValueError("Invalid export preset or resolution")
    captions=doc.get("captions",[])
    if not isinstance(captions,list) or len(captions)>500:raise ValueError("Invalid captions")
    end=0
    for c in captions:
        if not isinstance(c,dict) or set(c)!={"start","end","text"}:raise ValueError("Invalid caption")
        if type(c["start"]) is not int or type(c["end"]) is not int or not end<=c["start"]<c["end"]<=frames:raise ValueError("Caption range overlaps or exceeds timeline")
        if not isinstance(c["text"],str) or not c["text"].strip() or len(c["text"])>500 or any(ord(x)<32 and x!="\n" for x in c["text"]):raise ValueError("Invalid caption text")
        if any(not line.strip() for line in c["text"].splitlines()):raise ValueError("Blank caption lines are not supported")
        end=c["end"]

def timestamp(frame,fps):
    ms=round(frame*1000/fps)
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def srt(doc):
    return "\n\n".join(f"{i+1}\n{timestamp(c['start'],doc['fps'])} --> {timestamp(c['end'],doc['fps'])}\n{c['text']}" for i,c in enumerate(doc.get("captions",[])))+"\n"

def waveform(runtime,source,start,frames,fps):
    from .editorial import resolve,probe
    if any(type(x) is not int for x in (start,frames,fps)) or start<0 or not 1<=fps<=60 or not 1<=frames<=fps*600:raise ValueError("Invalid waveform range")
    path,_=resolve(runtime,source)
    if start+frames>int(probe(path).get("audio",0)*fps+0.00001):raise ValueError("Waveform exceeds audio stream")
    exe=shutil.which("ffmpeg")
    if not exe:raise ValueError("FFmpeg required")
    raw=subprocess.check_output([exe,"-nostdin","-v","error","-ss",str(start/fps),"-i",str(path),"-t",str(frames/fps),"-map","0:a:0","-ac","1","-ar","8000","-f","s16le","pipe:1"],timeout=45)
    samples=array.array("h");samples.frombytes(raw)
    if sys.byteorder!="little":samples.byteswap()
    bins=min(160,len(samples))
    if not bins:raise ValueError("No audio samples")
    return {"peaks":[round(max(abs(v) for v in samples[i*len(samples)//bins:(i+1)*len(samples)//bins])/32768,4) for i in range(bins)]}
