"""Conservative shot retiming; reject unsupported animated channels rather than silently corrupting them."""
from copy import deepcopy

def retime_camera_shot(shot, frames):
    if type(frames) is not int or not 1<=frames<=100000:
        raise ValueError("Invalid duration")
    result=deepcopy(shot)
    old=shot["frames"]
    if frames==old: return result
    if shot.get("animation") or shot.get("motions") or shot.get("physics") or shot.get("audio"):
        raise ValueError("Animated or audio shots require channel-aware retiming")
    keys=result["camera"]["keys"]
    if frames<len(keys) or (old==1 and len(keys)>1):
        raise ValueError("Not enough frames for distinct camera keys")
    previous=0
    for index,key in enumerate(keys):
        target=1 if old==1 else 1+round((key["frame"]-1)*(frames-1)/(old-1))
        key["frame"]=min(frames-(len(keys)-index-1),max(previous+1,target))
        previous=key["frame"]
    result["frames"]=frames
    return result

def retime_keyed_shot(shot, frames):
    """Retime explicit camera and object keyframes; reject implicit time sources."""
    if type(frames) is not int or not 1<=frames<=100000:
        raise ValueError("Invalid duration")
    result=deepcopy(shot)
    old=shot["frames"]
    if old==frames:return result
    if any(shot.get(key) for key in ("motions","physics","audio","motion","simulation")):
        raise ValueError("Implicit motion, physics and audio require separate retiming")
    def remap(keys):
        if len(keys)>frames:raise ValueError("Insufficient distinct frames")
        previous=0
        for i,key in enumerate(keys):
            target=1 if old==1 else 1+round((key["frame"]-1)*(frames-1)/(old-1))
            key["frame"]=min(frames-len(keys)+i+1,max(previous+1,target))
            previous=key["frame"]
    remap(result["camera"]["keys"])
    for track in result.get("animation",[]):
        if set(track)-{"target","keys","object","instance","id","interpolation","part"}:
            raise ValueError("Unsupported animation channel")
        remap(track["keys"])
    result["frames"]=frames
    return result
