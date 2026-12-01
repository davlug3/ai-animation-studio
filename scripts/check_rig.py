"""Run inside Blender on the rig-demo shot file."""
import bpy
import math
from mathutils import Vector
s=bpy.context.scene
arm=bpy.data.objects["hero.rig"]
target=bpy.data.objects["hero.ik.hand_l"]
maximum=0.0
for frame in range(s.frame_start,s.frame_end+1):
    s.frame_set(frame)
    bpy.context.view_layer.update()
    error=(arm.matrix_world @ arm.pose.bones["fore_l"].tail-target.matrix_world.translation).length
    maximum=max(maximum,error)
    assert error < .001, (frame,error)
    for name in ("upper_r","fore_r"):
        bone=arm.pose.bones[name]
        c=next(c for c in bone.constraints if c.type=="LIMIT_ROTATION")
        for axis in "xyz":
            angle=getattr(bone.rotation_euler,axis)
            assert getattr(c,"min_"+axis)-1e-5 <= angle <= getattr(c,"max_"+axis)+1e-5
    assert (bpy.data.objects["hero.fore_l"].matrix_world.translation - (arm.matrix_world @ arm.pose.bones["fore_l"].head)).length < .3
s.frame_set(s.frame_end)
bpy.context.view_layer.update()
assert abs(arm.pose.bones["upper_r"].rotation_euler.x-math.radians(30))<1e-5
print(f"PASS: {s.frame_end} frames, maximum IK error {maximum:.6f} m")
