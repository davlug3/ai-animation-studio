"""Configurable frame-sampled motion and broad-phase collision checks."""
import math

def evaluate(samples, policy, fps):
    issues=[]; maxima={}; overlaps=[]
    selected=set(policy.get("objects",[]))
    if not selected:raise ValueError("QA requires explicit object IDs")
    pairs=[tuple(p) for p in policy.get("collision_pairs",[])]
    for a,b in pairs:
        if a not in selected or b not in selected or a==b:raise ValueError("Invalid collision pair")
    previous=None; frame_count=0
    for sample in samples:
        frame_count+=1
        frame=sample["frame"]; objects=sample["objects"]
        for name in selected:
            if name not in objects:raise ValueError("Missing QA object: "+name)
            p=objects[name]["position"]
            if not all(math.isfinite(v) for v in p):issues.append(dict(code="nonfinite_position",frame=frame,object=name))
            if previous:
                dt=(frame-previous["frame"])/fps
                if dt<=0:raise ValueError("Frames must increase")
                speed=math.dist(p,previous["objects"][name]["position"])/dt
                maxima[name]=max(maxima.get(name,0),speed)
                if speed>policy.get("max_speed_m_s",float("inf")):issues.append(dict(code="speed_limit",object=name,frame=frame,value=speed))
        for a,b in pairs:
            aa,bb=objects[a]["bounds"],objects[b]["bounds"]
            depth=min(min(aa[1][i],bb[1][i])-max(aa[0][i],bb[0][i]) for i in range(3))
            if depth>policy.get("overlap_tolerance_m",.001):
                event=dict(code="aabb_overlap",frame=frame,objects=[a,b],depth_m=depth)
                overlaps.append(event)
                if policy.get("reject_overlap",False):issues.append(event)
        previous=sample
    return dict(passed=not issues,issues=issues,peak_speed_m_s=maxima,collision_candidates=overlaps,frames=frame_count,limitations=["Discrete frame sampling; no subframe guarantee","AABB overlap is a candidate, not mesh contact","Translation speed only; visual approval separate"])
