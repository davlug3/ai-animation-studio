import bpy
from mathutils import Vector
s=bpy.context.scene
arm=bpy.data.objects["hero.rig"]
prev={}; maximum=0.; sliding=0.
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f);bpy.context.view_layer.update()
    for side in ("l","r"):
        target=bpy.data.objects["hero.ik.ankle_"+side].matrix_world.translation.copy()
        actual=arm.matrix_world @ arm.pose.bones["shin_"+side].tail
        error=(actual-target).length; maximum=max(maximum,error)
        assert error<.002,(f,side,error)
        grounded=abs(target.z-.1)<1e-5
        if grounded and side in prev and prev[side][0]:
            delta=(actual-prev[side][1]).length; sliding=max(sliding,delta)
            assert delta<.003,(f,side,delta)
        prev[side]=(grounded,actual.copy())
print(f"PASS: max IK error {maximum:.6f} m; stance ankle displacement {sliding:.6f} m/frame")
