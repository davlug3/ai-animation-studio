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
            parts.append({"name":evaluated.name,"triangles":triangles})
            budget-=count
    finally:
        evaluated.to_mesh_clear()
Path(sys.argv[sys.argv.index("--")+1]).write_text(json.dumps({"frame":scene.frame_start,"parts":parts,"triangle_limit":60000,"remaining":budget},allow_nan=False,separators=(",",":")))
