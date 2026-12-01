"""Deterministic frame-sampled clip sequencing with linear overlap blending."""
from bisect import bisect_right

def lerp(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))

def target(track):
    return ("bone",track["bone"]) if "bone" in track else ("control",track["control"])

def sample(keys,field,frame):
    i=bisect_right([k["frame"] for k in keys],frame)
    if not i:return tuple(keys[0][field])
    if i==len(keys):return tuple(keys[-1][field])
    a,b=keys[i-1:i+1]
    return lerp(a[field],b[field],(frame-a["frame"])/(b["frame"]-a["frame"]))

def sample_clip(clip,frame,defaults):
    out=dict(defaults)
    for tr in clip["tracks"]:
        k=target(tr);field="rotation_deg" if k[0]=="bone" else "location"
        out[k]=sample(tr["keys"],field,frame)
    return out

def sequence(motions,clips,defaults,frames):
    """Bake one character timeline. At most two clips overlap; gaps hold pose."""
    ordered=sorted(motions,key=lambda m:m["start_frame"])
    pose=dict(defaults)
    for f in range(1,frames+1):
        active=[m for m in ordered if m["start_frame"]<=f<=m["start_frame"]+clips[m["clip"]]["frames"]-1]
        if active:
            poses=[sample_clip(clips[m["clip"]],f-m["start_frame"]+1,defaults) for m in active]
            pose=poses[-1]
            if len(active)==2:
                m,n=active
                end=m["start_frame"]+clips[m["clip"]]["frames"]-1
                t=(f-n["start_frame"])/max(1,end-n["start_frame"])
                t=t*t*(3-2*t)
                pose={k:lerp(poses[0][k],poses[1][k],t) for k in defaults}
        yield f,dict(pose)

def validate_sequence(motions,clips,require,path):
    prev=None; earlier_end=0
    for m in sorted(motions,key=lambda x:x["start_frame"]):
        start=m["start_frame"];end=start+clips[m["clip"]]["frames"]-1
        if prev:
            ps,pe=prev
            require(start>ps and end>pe,path,"motion intervals must advance")
            require(start>earlier_end,path,"three-way motion overlap is unsupported")
            require(start!=pe,path,"overlap must contain at least two frames")
            earlier_end=pe
        prev=start,end
