"""Inspect saved native scenes with Blender; structural QA, not visual approval."""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def inspect_scene():
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    objects=[]
    issues=[]
    surfaces=[]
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
            if not obj.hide_render and points and finite:
                degenerate=sum(poly.area <= 1e-12 for poly in mesh.polygons)
                if degenerate:
                    issues.append({"severity":"warning","code":"degenerate_face","object":obj.name,"count":degenerate})
                # Bounded surface intersection candidates, never an exact penetration test.
                if len(surfaces)<64 and len(mesh.polygons)<=20000:
                    polygons=[tuple(poly.vertices) for poly in mesh.polygons]
                    if polygons:
                        tree=BVHTree.FromPolygons(points,polygons)
                        lo=[min(p[i] for p in points) for i in range(3)]
                        hi=[max(p[i] for p in points) for i in range(3)]
                        surfaces.append((obj.name,tree,lo,hi))
                if camera and camera.data.type in ("PERSP","ORTHO"):
                    # Ray test a bounded set of mesh vertices, ignoring self-hits.
                    tested=blocked=0
                    origin=camera.matrix_world.translation
                    direction=camera.matrix_world.to_quaternion() @ Vector((0,0,-1))
                    for point in points[::max(1,len(points)//16)][:16]:
                        projection=world_to_camera_view(scene,camera,point)
                        if not (0<=projection.x<=1 and 0<=projection.y<=1 and camera.data.clip_start<projection.z<camera.data.clip_end):
                            continue
                        ray_origin=origin if camera.data.type=="PERSP" else point-direction*projection.z
                        ray=point-ray_origin
                        distance=ray.length
                        if distance<=1e-4:continue
                        hit,_,_,_,obstacle,_=scene.ray_cast(deps,ray_origin,ray.normalized(),distance=distance-1e-4)
                        tested+=1
                        if hit and obstacle.original!=obj.original and not obstacle.hide_render:blocked+=1
                    if tested>=4 and blocked/tested>=.75:
                        issues.append({"severity":"info","code":"occlusion_candidate","object":obj.name,"blocked_samples":blocked,"tested_samples":tested})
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
    for i,(a,tree,lo,hi) in enumerate(surfaces):
        for b,other,blo,bhi in surfaces[i+1:]:
            if min(min(hi[k],bhi[k])-max(lo[k],blo[k]) for k in range(3))<=1e-6:continue
            if tree.overlap(other):
                issues.append({"severity":"info","code":"mesh_surface_intersection_candidate","objects":[a,b]})
    counts=Counter(o.type for o in scene.objects)
    if not counts["LIGHT"] and not scene.world:
        issues.append({"severity":"warning","code":"no_lights_or_world"})
    if not any(o["render_visible"] for o in objects):
        issues.append({"severity":"error","code":"no_renderable_meshes"})
    return {"version":1,"frame":scene.frame_current,"counts":dict(counts),"camera":camera.name if camera else None,
            "objects":objects,"issues":issues,"structural_pass":not any(i["severity"]=="error" for i in issues),
            "limitations":["Single evaluated frame","Camera bounds are projections of world AABBs, not visibility or occlusion tests","Bounded BVH surface intersections and vertex ray samples; intentional contact, containment, transparent materials and hidden geometry require manual review"]}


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
