"""Isolated rig stress poses; never overwrite approved animation."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Quaternion
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
control=bpy.data.objects['hero.rig']
root=bpy.data.objects['hero']
control.animation_data_clear()
root.animation_data_clear()
root.location=(0,0,0)
root.rotation_euler=(0,0,0)
for pb in control.pose.bones:
    pb.matrix_basis.identity()
    pb.rotation_mode='QUATERNION'
poses=[
    ('rest',{}),
    ('arms_lowered',{'upper_arm_l':('X',-55),'upper_arm_r':('X',55)}),
    ('arms_raised',{'upper_arm_l':('X',75),'upper_arm_r':('X',-75)}),
    ('elbows_flexed',{'forearm_l':('X',120),'forearm_r':('X',-120)}),
    ('forearm_twist',{'forearm_l':('Y',90),'forearm_r':('Y',-90)}),
    ('knee_flexion',{'shin_l':('X',95),'shin_r':('X',95)}),
]
axes={'X':(1,0,0),'Y':(0,1,0),'Z':(0,0,1)}
for f,(name,changes) in enumerate(poses,1):
    s.timeline_markers.new(name,frame=f)
    for pb in control.pose.bones:
        axis,angle=changes.get(pb.name,('X',0))
        pb.rotation_quaternion=Quaternion(axes[axis],math.radians(angle))
        pb.keyframe_insert(data_path='rotation_quaternion',frame=f)
s.frame_start=1;s.frame_end=len(poses)
(out/'poses.json').write_text(json.dumps([{'frame':i,'name':name,'local_rotations':changes} for i,(name,changes) in enumerate(poses,1)],indent=2))
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((out/'stress.blend').resolve()))
