"""Inspect saved native scenes with Blender; structural QA, not visual approval."""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def inspect_scene():
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    objects=[]
    issues=[]
    camera=scene.camera
    if camera is None:
        issues.append({"severity":"error","code":"missing_camera"})
    for obj in sorted(scene.objects,key=lambda item:item.name):
        if obj.type!="MESH":
            continue
        evaluated=obj.evaluated_get(deps)
        mesh=evaluated.to_mesh()
        try:
            points=[evaluated.matrix_world @ v.co for v in mesh.vertices]
            finite=all(math.isfinite(c) for p in points for c in p)
            entry={"id":obj.name,"vertices":len(mesh.vertices),"faces":len(mesh.polygons),
                   "materials":[m.name for m in mesh.materials if m],
                   "render_visible":not obj.hide_render}
            if not obj.hide_render:
                if not points or not mesh.polygons:
                    issues.append({"severity":"error","code":"empty_mesh","object":obj.name})
                if not finite:
                    issues.append({"severity":"error","code":"nonfinite_geometry","object":obj.name})
                if not entry["materials"]:
                    issues.append({"severity":"warning","code":"missing_material","object":obj.name})
            if points and finite:
                lo=[min(p[i] for p in points) for i in range(3)]
                hi=[max(p[i] for p in points) for i in range(3)]
                entry["bounds_m"]={"min":lo,"max":hi}
                if camera:
                    projected=[world_to_camera_view(scene,camera,Vector((x,y,z))) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
                    entry["camera_bounds"]={"min":[min(p[i] for p in projected) for i in range(3)],"max":[max(p[i] for p in projected) for i in range(3)]}
            objects.append(entry)
        finally:
            evaluated.to_mesh_clear()
    counts=Counter(o.type for o in scene.objects)
    if not counts["LIGHT"] and not scene.world:
        issues.append({"severity":"warning","code":"no_lights_or_world"})
    if not any(o["render_visible"] for o in objects):
        issues.append({"severity":"error","code":"no_renderable_meshes"})
    return {"version":1,"frame":scene.frame_current,"counts":dict(counts),"camera":camera.name if camera else None,
            "objects":objects,"issues":issues,"structural_pass":not any(i["severity"]=="error" for i in issues),
            "limitations":["Single evaluated frame","Camera bounds are projections of world AABBs, not visibility or occlusion tests","No visual quality or collision guarantee"]}


if __name__=="__main__":
    path=Path(sys.argv[sys.argv.index("--")+1])
    scene=bpy.context.scene
    frames=sorted({scene.frame_start,(scene.frame_start+scene.frame_end)//2,scene.frame_end})
    reports=[]
    for frame in frames:
        scene.frame_set(frame)
        reports.append(inspect_scene())
    result=reports[0]
    result["sampled_frames"]=frames
    result["temporal_samples"]=[{"frame":r["frame"],"issues":r["issues"],"objects":r["objects"]} for r in reports]
    result["issues"]=[dict(i,frame=r["frame"]) for r in reports for i in r["issues"]]
    result["structural_pass"]=all(r["structural_pass"] for r in reports)
    result["limitations"][0]="Representative start/middle/end frames only"
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
