"""Export a bounded evaluated first-frame mesh snapshot for the workspace."""
import bpy
import json
import sys
from pathlib import Path
scene=bpy.context.scene
scene.frame_set(scene.frame_start)
deps=bpy.context.evaluated_depsgraph_get()
parts=[]
budget=60000
def owner(obj):
    while obj is not None:
        if obj.get("workspace_instance_id"):
            return obj["workspace_instance_id"]
        obj=obj.parent
    return None
roots={o["workspace_instance_id"]:o for o in scene.objects if o.get("workspace_instance_id")}
for item in deps.object_instances:
    evaluated=item.object
    if evaluated.type!="MESH" or evaluated.hide_render:continue
    matrix=item.matrix_world.copy()
    mesh=evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        count=len(mesh.loop_triangles)
        if count>budget:
            continue
        triangles=[]
        for tri in mesh.loop_triangles:
            triangles.append([list(matrix @ mesh.vertices[i].co) for i in tri.vertices])
        if triangles:
            instance=owner(item.parent) if item.is_instance else owner(evaluated)
            parts.append({"name":evaluated.name,"instance":instance,"triangles":triangles})
            budget-=count
    finally:
        evaluated.to_mesh_clear()
Path(sys.argv[sys.argv.index("--")+1]).write_text(json.dumps({"frame":scene.frame_start,"parts":parts,"roots":{k:[list(row) for row in v.matrix_world] for k,v in roots.items()},"triangle_limit":60000,"remaining":budget},allow_nan=False,separators=(",",":")))
