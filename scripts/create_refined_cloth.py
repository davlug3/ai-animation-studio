"""Generate a reproducible higher-resolution drape benchmark."""
import json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]/"benchmarks"
src=root/"physics-cloth";dest=root/"physics-cloth-refined";dest.mkdir(exist_ok=True)
assets=json.loads((src/"assets.json").read_text())
sheet=next(a for a in assets["assets"] if a["id"]=="sheet")["parts"][0]["mesh"]
n=41
sheet["vertices"]=[[round(i/(n-1)*1.8-.9,6),round(j/(n-1)*1.8-.9,6),0] for j in range(n) for i in range(n)]
sheet["faces"]=[[j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i] for j in range(n-1) for i in range(n-1)]
fabric=next(m for m in assets["materials"] if m["id"]=="fabric")
fabric.update(base_color=[.38,.055,.023],roughness=.78,surface=dict(kind="fabric",scale=[450,450,450],contrast=.14,sheen=.45,bump_distance_m=.0003,bump_strength=.25))
prod=json.loads((src/"production.json").read_text());prod["resolution"]=[320,180];prod["render"]["samples"]=16
scene=prod["scenes"][0];cloth=scene["physics"]["cloth"][0]
cloth.update(quality=12,vertex_mass_kg=.0043,tension_stiffness=12,compression_stiffness=12,shear_stiffness=6,bending_stiffness=.025,collision_distance_m=.004,thickness_m=.0015,surface_subdivision=1,air_damping=1)
for collider in scene["physics"]["colliders"]:collider["thickness_outer_m"]=.003
scene["lights"][0]["power_w"]=650;scene["world_strength"]=.65
scene["instances"][2]["transform"]["location"][2]=1.28
prod["shots"][0]["frames"]=96
brief=json.loads((src/"brief.json").read_text());brief["limitations"].append("Uncalibrated cloth parameters; subdivision can alter visual contact after simulation.")
for name,data in [("assets",assets),("production",prod),("brief",brief)]:
 (dest/(name+".json")).write_text(json.dumps(data,separators=(",",":"))+"\n")
