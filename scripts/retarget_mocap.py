"""Retarget captured limb directions to the humanoid; ground alignment, not foot locking."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;hero=bpy.data.objects["hero"];target=bpy.data.objects["hero.rig"]
hero.animation_data_clear();target.animation_data_clear();hero.location=(0,0,0)
for b in target.pose.bones:
    for c in list(b.constraints):b.constraints.remove(c)
    b.matrix_basis.identity();b.rotation_mode="QUATERNION"
s.render.fps=24
bpy.ops.import_anim.bvh(filepath=str(Path("assets/mocap/raw/07_01.bvh").resolve()),axis_forward='-Z',axis_up='Y')
source=bpy.context.object;source.scale=(.055,)*3
def pos(n):return source.matrix_world@source.pose.bones[n].head
mapping=[("pelvis","Hips","Spine"),("spine","Spine","Neck"),("neck","Neck","Head")]
for suffix,side in (("l","Right"),("r","Left")):
    mapping.extend([(f"upper_arm_{suffix}",side+"Arm",side+"ForeArm"),(f"forearm_{suffix}",side+"ForeArm",side+"Hand"),(f"thigh_{suffix}",side+"UpLeg",side+"Leg"),(f"shin_{suffix}",side+"Leg",side+"Foot"),(f"foot_{suffix}",side+"Foot",side+"ToeBase")])
s.frame_set(2);origin=pos("Hips").copy()
scale=.81/((pos("LeftUpLeg")-pos("LeftLeg")).length+(pos("LeftLeg")-pos("LeftFoot")).length)
base=(origin.z-min(pos("LeftFoot").z,pos("RightFoot").z))*scale+.10-.88
s.frame_start=1;s.frame_end=62
# Sample source first, independent of target key insertion.
samples=[]
for f in range(1,63):
    s.frame_set(2+(f-1)*5)
    samples.append(((pos("Hips")-origin)*scale,{n:(pos(b)-pos(a)).normalized() for n,a,b in mapping}))
errors=[]
for f,(root,directions) in enumerate(samples,1):
    s.frame_set(f);hero.location=root+Vector((0,0,base));bpy.context.view_layer.update()
    for name,_,_ in mapping:
        pb=target.pose.bones[name];rest=pb.bone.matrix_local.to_quaternion()
        desired=(rest@Vector((0,1,0))).rotation_difference(directions[name])@rest
        matrix=desired.to_matrix().to_4x4();matrix.translation=pb.head
        pb.matrix=matrix;bpy.context.view_layer.update()
        pb.keyframe_insert(data_path="rotation_quaternion",frame=f)
        errors.append(math.degrees((pb.tail-pb.head).normalized().angle(directions[name])))
    hero.keyframe_insert(data_path="location",frame=f)
def sole():
    dg=bpy.context.evaluated_depsgraph_get();low={}
    for side in ("l","r"):
        verts=[]
        for prefix in ("shoe_","toe_mesh_"):
            ob=bpy.data.objects["hero."+prefix+side].evaluated_get(dg);mesh=ob.to_mesh()
            try:verts.extend(ob.matrix_world@v.co for v in mesh.vertices)
            finally:ob.to_mesh_clear()
        h=min(v.z for v in verts);near=[v for v in verts if v.z<h+.015];low[side]=(h,sum(near,Vector())/len(near))
    return low
roots=[];minimum=1e9
for f in range(1,63):
    s.frame_set(f);bpy.context.view_layer.update();roots.append(hero.location.copy());minimum=min(minimum,*(v[0] for v in sole().values()))
for f,r in enumerate(roots,1):
    s.frame_set(f);hero.location=r-Vector((0,0,minimum));hero.keyframe_insert(data_path="location",frame=f)
max_clear=0;penetration=0;step=0;prev={}
cam=s.camera;cam.animation_data_clear();cam.data.type="ORTHO";cam.data.ortho_scale=3.4
for f in range(1,63):
    s.frame_set(f);bpy.context.view_layer.update();row=sole()
    max_clear=max(max_clear,min(v[0] for v in row.values()));penetration=max(penetration,-min(v[0] for v in row.values()))
    for side,(h,p) in row.items():
        if h<.035 and side in prev and prev[side][0]<.035:
            delta=p-prev[side][1];step=max(step,Vector((delta.x,delta.y)).length)
        prev[side]=(h,p.copy())
    center=hero.location+Vector((0,0,.95));cam.location=center+Vector((3,-5,.8));cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    for prop in ("location","rotation_euler"):cam.keyframe_insert(data_path=prop,frame=f)
source.hide_render=True;s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"grounded.blend"))
report=dict(frames=62,scale=scale,max_direction_error_deg=max(errors),vertical_offset_m=-minimum,max_penetration_mm=penetration*1000,max_lowest_sole_height_mm=max_clear*1000,max_near_ground_proxy_step_mm=step*1000,contact_locked=False)
(out/"ground-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(report)
