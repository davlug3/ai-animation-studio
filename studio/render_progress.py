"""Read live production progress from actual output files, without touching render state."""
import json
import time
from pathlib import Path

STAGES={"validated":"Validating project","build":"Building Blender scenes","render":"Rendering frames","inspection":"Checking rendered scenes","ready_for_review":"Ready for review","failed":"Render failed"}

def progress(folder, now=None):
    folder=Path(folder)
    manifests=sorted(folder.glob("director-*/run.json"))
    if not manifests:return None
    path=manifests[-1]
    try:
        run=json.loads(path.read_text())
        total=sum(s["frames"] for s in run["shots"])
        done=0; stamps=[]; current=None; shot_done=0; shot_total=0
        for s in run["shots"]:
            base=path.parent/s["id"];count=0
            for f in base.glob("[0-9][0-9][0-9][0-9][0-9][0-9].png"):
                if not 1<=int(f.stem)<=s["frames"]:continue
                try:
                    with f.open("rb") as stream:
                        if f.stat().st_size<20:continue
                        stream.seek(-12,2)
                        if stream.read()!=b"\x00\x00\x00\x00IEND\xaeB\x60\x82":continue
                    stamps.append(f.stat().st_mtime);count+=1
                except OSError:continue
            done+=count
            if current is None and count<s["frames"]:
                current=s["id"];shot_done=count;shot_total=s["frames"]
        stage=run.get("status","validated")
        t=now if now is not None else time.time()
        stamps.sort()
        elapsed=max(0,t-stamps[0]) if stamps else None
        eta=None
        if stage=="render" and 1<done<total and len(stamps)>1:
            eta=max(0,(stamps[-1]-stamps[0])/(len(stamps)-1)*(total-done))
        label=STAGES.get(stage,stage)
        if stage=="render" and done==total:label="Preparing preview videos"
        return {"stage":label,"phase":stage,"completed_frames":done,"total_frames":total,"percent":round(100*done/total,1) if total else 0,"shot":current,"shot_completed":shot_done,"shot_total":shot_total,"render_elapsed_seconds":round(elapsed) if elapsed is not None and stage=="render" else None,"eta_seconds":round(eta) if eta is not None else None,"updated_at":t}
    except (OSError,ValueError,KeyError,TypeError):return None
