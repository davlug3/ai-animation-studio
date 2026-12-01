import bpy
import math
s=bpy.context.scene
arm=bpy.data.objects["hero.rig"]
ob=bpy.data.objects["hero.arm_l"]
def vertices(f):
    s.frame_set(f);bpy.context.view_layer.update()
    evaluated=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:return [v.co.copy() for v in mesh.vertices]
    finally:evaluated.to_mesh_clear()
a=vertices(1);b=vertices(8);c=vertices(16)
movement=max((x-y).length for x,y in zip(a,b))
assert movement>.05,movement
assert max((x-y).length for x,y in zip(a,c))<1e-5
assert all(math.isfinite(v) for p in b for v in p)
assert len(arm.data.bones)==16
assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in ob.data.vertices)
assert max((x-v.co).length for x,v in zip(a,ob.data.vertices))<1e-5
print(f"PASS: {len(a)} arm vertices; maximum movement {movement:.4f} m; rest pose recovered")
