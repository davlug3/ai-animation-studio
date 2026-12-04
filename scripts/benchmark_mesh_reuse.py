"""Measure one workspace build, using the same spec for both reuse modes."""
import sys
from pathlib import Path
import time
import json
import resource
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"studio"))
import bpy
from spec import load_v2
from scene_v2 import build
d,c=load_v2(root/"benchmarks/workspace-geometry/production.json")
out=root/"output/geometry-performance"
out.mkdir(parents=True,exist_ok=True)
label=sys.argv[-1]
start=time.perf_counter()
build(d,c,d["shots"][0],out/(label+".blend"))
elapsed=time.perf_counter()-start
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
unique={o.data for o in meshes}
result={"mode":label,"seconds":elapsed,"mesh_objects":len(meshes),"unique_meshes":len(unique),"stored_vertices":sum(len(m.vertices) for m in unique),"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"blend_bytes":(out/(label+".blend")).stat().st_size}
(out/(label+".json")).write_text(json.dumps(result,indent=2))
print(result,flush=True)
