"""Run with blender -b --python-exit-code 1 --python scripts/check_geometry_blender.py."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"studio"))
import bpy
import bmesh
from geometry import create_geometry
from modifiers import configure_modifiers

bpy.ops.wm.read_factory_settings(use_empty=True)
c=bpy.context.scene.collection
def check(obj):
    bpy.context.view_layer.update()
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    bm=bmesh.new();bm.from_mesh(mesh)
    assert len(bm.faces)>0 and all(e.is_manifold for e in bm.edges),obj.name
    assert bm.calc_volume(signed=True)>0,obj.name
    print(obj.name,len(bm.verts),len(bm.faces),flush=True)
    bm.free();evaluated.to_mesh_clear()
for kind,spec in [
    ("lathe",{"profile":[[0,0],[1,0],[1,2],[.8,2],[.8,.2],[0,.2]]}),
    ("torus",{"major_radius":1,"minor_radius":.2}),
    ("curve",{"points":[[0,0,0],[0,0,2],[1,0,3]],"radius":.1}),
]:
    check(create_geometry(kind,spec,kind,c))
panel=create_geometry("mesh",{"vertices":[[0,0,0],[2,0,0],[2,2,0],[0,2,0]],"faces":[[0,1,2,3]]},"panel",c)
configure_modifiers(panel,[{"kind":"solidify","thickness":.2},{"kind":"subdivision","levels":1,"mode":"SIMPLE"}],{})
check(panel)
bpy.ops.mesh.primitive_cube_add(size=1,location=(1,1,0))
cutter=bpy.context.object
configure_modifiers(panel,[{"kind":"boolean","operation":"DIFFERENCE","target":"cutter"}],{"cutter":cutter})
check(panel)
assert [m.type for m in panel.modifiers]==["SOLIDIFY","SUBSURF","BOOLEAN"]
