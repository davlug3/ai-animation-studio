"""Run explicit production QA policy on every integer frame in Blender."""
import bpy
import json
import sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from studio.quality import evaluate

def collect(scene,policy):
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame)
        deps=bpy.context.evaluated_depsgraph_get()
        objects={}
        for name in policy["objects"]:
            obj=scene.objects.get(name)
            if obj is None:raise ValueError("Missing QA object: "+name)
            ev=obj.evaluated_get(deps)
            meshes=[o.evaluated_get(deps) for o in [obj,*obj.children_recursive] if o.type=="MESH"]
            points=[m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            if not points:raise ValueError("QA object has no mesh bounds: "+name)
            objects[name]={"position":list(ev.matrix_world.translation),"bounds":[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]}
        yield {"frame":frame,"objects":objects}

if __name__=="__main__":
    policy,out=sys.argv[sys.argv.index("--")+1:]
    cfg=json.loads(Path(policy).read_text())
    scene=bpy.context.scene
    result=evaluate(collect(scene,cfg),cfg,scene.render.fps/scene.render.fps_base)
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
