"""Deterministic, bounded terrain placement with static distance-based LOD."""
import math
import random

def scatter(spec, height, slope):
    rng=random.Random(spec["seed"])
    x0,y0,x1,y1=spec["bounds"]
    if not x0<x1 or not y0<y1:raise ValueError("Invalid scatter bounds")
    count=spec["count"]; spacing=spec.get("spacing_m",0)
    if not 0<=count<=100000 or spacing<0:raise ValueError("Invalid scatter limits")
    origin=spec.get("lod_origin",[0,0,0])
    lod=sorted(spec["lod"],key=lambda v:v["max_distance_m"])
    if not lod:raise ValueError("LOD asset list is empty")
    excluded=spec.get("exclude",[])
    cells={}; result=[]
    clusters=spec.get("clusters")
    centers=[(rng.uniform(x0,x1),rng.uniform(y0,y1)) for _ in range(clusters["count"])] if clusters else []
    for _ in range(count*20):
        if len(result)==count:break
        x=rng.uniform(x0,x1);y=rng.uniform(y0,y1)
        if centers and rng.random()<clusters["fraction"]:
            cx,cy=rng.choice(centers);x=rng.gauss(cx,clusters["radius_m"]/2);y=rng.gauss(cy,clusters["radius_m"]/2)
            if not (x0<=x<=x1 and y0<=y<=y1):continue
        if any(a<=x<=c and b<=y<=d for a,b,c,d in excluded):continue
        z=height(x,y)
        if z is None or slope(x,y)>spec.get("max_slope_deg",45):continue
        if not math.isfinite(z):raise ValueError("Non-finite terrain height")
        if spacing:
            cell=(math.floor(x/spacing),math.floor(y/spacing))
            if any((x-px)**2+(y-py)**2<spacing**2 for i in (-1,0,1) for j in (-1,0,1) for px,py in cells.get((cell[0]+i,cell[1]+j),[])):continue
        distance=math.dist((x,y,z),origin)
        asset=next((v["asset"] for v in lod if distance<=v["max_distance_m"]),None)
        if asset is None:continue
        scale=rng.uniform(*spec.get("scale_range",[1,1]))
        result.append(dict(id=f'{spec["id"]}_{len(result):05d}',asset=asset,transform=dict(location=[x,y,z],rotation_deg=[0,0,rng.uniform(0,360)],scale=[scale]*3)))
        if spec.get("ground_contact"):result[-1]["ground_contact"]={"terrain":spec["terrain"],"sink_m":spec.get("sink_m",0)}
        if spacing:cells.setdefault(cell,[]).append((x,y))
    return result
