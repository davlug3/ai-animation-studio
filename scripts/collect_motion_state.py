"""Inspect scene inventory, rest geometry and evaluated motion without editing input."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
out=Path(sys.argv[sys.argv.index("--")+1])
a=bpy.data.objects["hero.rig"]; root=bpy.data.objects["hero"]
def vec(v):return list(v)
def bounds(vs):
    vs=list(vs)
    return [list(map(min,zip(*vs))),list(map(max,zip(*vs)))] if vs else None
def descendants(o):
    return o==root or o.parent is not None and descendants(o.parent)
meshes=[o for o in s.objects if o.type=="MESH" and descendants(o)]
inventory=[]
for o in s.objects:
    inventory.append(dict(name=o.name,type=o.type,parent=o.parent.name if o.parent else None,hidden=o.hide_render,scale=vec(o.scale),materials=[m.name for m in o.data.materials if m] if o.type=="MESH" else [],modifiers=[m.type for m in o.modifiers],local_bounds=bounds(o.bound_box) if o.type=="MESH" else None,world_bounds=bounds(o.matrix_world@Vector(v) for v in o.bound_box) if o.type=="MESH" else None))
bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,head=vec(b.head_local),tail=vec(b.tail_local),axes=[vec(b.matrix_local.col[i][:3]) for i in range(3)],length=b.length,constraints=[c.type for c in a.pose.bones[b.name].constraints]) for b in a.data.bones]
def vertices(o,dg):
    e=o.evaluated_get(dg);m=e.to_mesh()
    try:return [e.matrix_world@v.co for v in m.vertices]
    finally:e.to_mesh_clear()
def p(n,tail=False):
    b=a.pose.bones[n];return a.matrix_world@(b.tail if tail else b.head)
rows=[]
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    vs={o.name:vertices(o,dg) for o in meshes}
    row=dict(frame=f,root=vec(root.matrix_world.translation),pelvis=vec(p("pelvis")),bounds=bounds(v for vv in vs.values() for v in vv),torso=vec((p("neck")-p("pelvis")).normalized()),bones={b.name:dict(head=vec(a.matrix_world@b.head),tail=vec(a.matrix_world@b.tail),rotation=vec(b.matrix.to_quaternion()),scale=vec(b.matrix.to_scale())) for b in a.pose.bones})
    for side in ("l","r"):
        foot=[v for name,vv in vs.items() if name in ("hero.shoe_"+side,"hero.toe_mesh_"+side) for v in vv]
        lo=min(v.z for v in foot);near=[v for v in foot if v.z<lo+.005]
        row[side]=dict(ankle=vec(p("foot_"+side)),knee=vec(p("shin_"+side)),hip=vec(p("thigh_"+side)),forward=vec((p("foot_"+side,True)-p("foot_"+side)).normalized()),sole=lo,contact_proxy=vec(sum(near,Vector())/len(near)))
    rows.append(row)
out.write_text(json.dumps(dict(scene=bpy.data.filepath,unit_scale=s.unit_settings.scale_length,inventory=inventory,bones=bones,character_meshes=[o.name for o in meshes],frames=rows),indent=2)+"\n")
print("Exported",len(inventory),"objects",len(bones),"bones",len(rows),"frames")
