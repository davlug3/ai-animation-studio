"""Prototype contact-aware two-bone IK, preserving captured upper-body animation."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector, Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.contact import transition_weight,knee_geometry
s=bpy.context.scene;hero=bpy.data.objects['hero'];arm=bpy.data.objects['hero.rig']
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.parameter_spec import load_parameters
args=sys.argv[sys.argv.index('--')+1:]
params=load_parameters(Path(__file__).resolve().parents[1]/'studio/parameters/walking.json',args[1] if len(args)>1 else None)
(out/'parameters.json').write_text(json.dumps(params,indent=2))

frames=list(range(s.frame_start,s.frame_end+1));sides=('l','r')
def sole(side):
    dg=bpy.context.evaluated_depsgraph_get();vs=[]
    for prefix in ('shoe_','toe_mesh_'):
        ob=bpy.data.objects['hero.'+prefix+side].evaluated_get(dg);mesh=ob.to_mesh()
        try:vs.extend(ob.matrix_world@v.co for v in mesh.vertices)
        finally:ob.to_mesh_clear()
    return min(v.z for v in vs)
def point(side):return arm.matrix_world@arm.pose.bones['foot_'+side].head
samples={}; poses={}
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
    poses[f]={n:arm.pose.bones[n].matrix.copy() for side in sides for n in ('thigh_'+side,'shin_'+side,'foot_'+side)}
    samples[f]={side:(point(side).copy(),sole(side),arm.pose.bones['foot_'+side].matrix.to_quaternion().copy()) for side in sides}
# Stance inferred from relative ankle height and horizontal speed. Only
# contiguous low-speed intervals of at least three frames are locked.
intervals={side:[] for side in sides}
for side in sides:
    run=[]
    for f in frames:
        p,h,_=samples[f][side]
        a=samples[max(frames[0],f-1)][side][0];b=samples[min(frames[-1],f+1)][side][0]
        speed=Vector((b.x-a.x,b.y-a.y)).length/2
        other=samples[f]['r' if side=='l' else 'l'][1]
        active=h<=other+.025 and speed<.045
        if active:run.append(f)
        elif run:
            if len(run)>=3:intervals[side].append(run)
            run=[]
    if len(run)>=3:intervals[side].append(run)
print('STANCE',intervals)
# A fixed shoe frame in world space; roll around named sole landmarks.
# Source foot pitch is replaced only in stance, with a smooth heel-to-ball rocker.
goals={side:{} for side in sides}; orientations={side:{} for side in sides}; landmarks={side:{} for side in sides}
for side in sides:
    foot=arm.data.bones['foot_'+side];x=foot.head_local.x
    rest=foot.matrix_local.to_quaternion()
    for run in intervals[side]:
        center=sum((samples[f][side][0] for f in run),Vector())/len(run)
        for i,f in enumerate(run):
            t=i/max(1,len(run)-1)
            from studio.contact import smoothstep
            angle=math.radians(-params["heel_angle"]*(1-smoothstep(t/.25)) if t<.25 else params["toe_angle"]*smoothstep((t-.65)/.35) if t>.65 else 0)
            q=Quaternion((1,0,0),angle)
            y=.065 if angle<0 else -.12 if angle>0 else 0
            pivot=Vector((0,y,-.1))
            anchor=Vector((center.x,center.y+y,0))
            goals[side][f]=anchor-q@pivot
            orientations[side][f]=q@rest
            landmarks[side][f]=(Vector((x,y,0)),anchor, 'heel' if angle<0 else 'ball' if angle>0 else 'flat')
# Blend contact displacement into adjacent swing frames, leaving locked
# samples unchanged. Preserve the measured knee bend plane analytically.
targets={side:{} for side in sides}
for side in sides:
    for f in frames:
        p,h,_=samples[f][side]
        if f in goals[side]:
            targets[side][f]=goals[side][f].copy();continue
        target=p.copy()
        if goals[side]:
            edge=min(goals[side],key=lambda g:abs(g-f))
            w=transition_weight(abs(edge-f),8)
            delta=goals[side][edge]-samples[edge][side][0]
            target.x+=w*delta.x;target.y+=w*delta.y
        target.z+=max(0.,.005-h)
        if goals[side]:
            target.z-=w*min(max(0.,h),.06)
        targets[side][f]=target
roots={}
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
    drop=-params["pelvis_bias"]/1000
    for side in sides:
        hip=arm.matrix_world@arm.pose.bones['thigh_'+side].head
        delta=hip-targets[side][f]
        reach=(arm.data.bones['thigh_'+side].length+arm.data.bones['shin_'+side].length)*params["leg_extension"]/100
        horizontal=delta.x**2+delta.y**2
        drop=max(drop,delta.z-math.sqrt(max(0.,reach**2-horizontal)))
    roots[f]=(hero.location.copy(),max(-params["pelvis_bias"]/1000,drop))
envelope={f:max(-params["pelvis_bias"]/1000+(roots[g][1]+params["pelvis_bias"]/1000)*transition_weight(abs(f-g),5) for g in frames) for f in frames}
for f in frames:
    s.frame_set(f)
    drop=max(roots[f][1],sum(envelope[min(frames[-1],max(frames[0],f+i))]*w for i,w in zip(range(-2,3),(1,4,6,4,1)))/16)
    hero.location=roots[f][0]-Vector((0,0,drop))
    hero.keyframe_insert(data_path='location',frame=f)
previous={};plane_error=0.;all_error=0.;max_angular_step=0.;prev_rot={}
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
    inv=arm.matrix_world.inverted()
    for side in sides:
        thigh=arm.pose.bones['thigh_'+side];shin=arm.pose.bones['shin_'+side];foot=arm.pose.bones['foot_'+side]
        hip=thigh.head.copy();goal=inv@targets[side][f]
        axis=(goal-hip).normalized();distance=(goal-hip).length
        upper=thigh.bone.length;lower=shin.bone.length
        along,height=knee_geometry(distance,upper,lower)
        original=poses[f];oldhip=original[thigh.name].translation;oldknee=original[shin.name].translation;oldankle=original[foot.name].translation
        oldaxis=(oldankle-oldhip).normalized()
        bend=oldknee-oldhip; bend-=oldaxis*bend.dot(oldaxis)
        # Transport source knee plane to corrected hip-to-ankle direction.
        bend=oldaxis.rotation_difference(axis)@bend
        bend-=axis*bend.dot(axis)
        if bend.length<1e-5:
            bend=previous.get(side,Vector((0,-1,0))).copy();bend-=axis*bend.dot(axis)
        bend.normalize();previous[side]=bend.copy()
        knee=hip+axis*along+bend*height
        for pb,start,end in ((thigh,hip,knee),(shin,knee,goal)):
            old=original[pb.name].to_quaternion()
            direction=(end-start).normalized()
            q=(old@Vector((0,1,0))).rotation_difference(direction)@old
            mat=q.to_matrix().to_4x4();mat.translation=pb.head
            pb.matrix=mat;bpy.context.view_layer.update()
            local=pb.rotation_quaternion.copy()
            if pb.name in prev_rot:
                local.make_compatible(prev_rot[pb.name])
                max_angular_step=max(max_angular_step,math.degrees(prev_rot[pb.name].rotation_difference(local).angle))
            pb.rotation_quaternion=local;prev_rot[pb.name]=local.copy()
            pb.keyframe_insert(data_path='rotation_quaternion',frame=f)
        # Keep source foot orientation independent of altered knee angles.
        q=orientations[side].get(f)
        if q is None:
            q=original[foot.name].to_quaternion()
            if orientations[side]:
                edge=min(orientations[side],key=lambda g:abs(g-f))
                q=q.slerp(orientations[side][edge],transition_weight(abs(edge-f),8))
        mat=q.to_matrix().to_4x4();mat.translation=foot.head
        foot.matrix=mat;bpy.context.view_layer.update()
        foot.keyframe_insert(data_path='rotation_quaternion',frame=f)
        toe=arm.pose.bones['toe_'+side]
        toe.rotation_mode='QUATERNION'
        toe.rotation_quaternion=Quaternion((1,0,0),0)
        if f in landmarks[side] and landmarks[side][f][2]=='ball':
            # Toe world rest orientation; its sole stays on the floor.
            tm=toe.bone.matrix_local.copy();tm.translation=toe.head;toe.matrix=tm
        toe.keyframe_insert(data_path='rotation_quaternion',frame=f)
        bpy.context.view_layer.update()
        actual=shin.head-hip;actual-=axis*actual.dot(axis)
        if actual.length>1e-5:plane_error=max(plane_error,math.degrees(actual.angle(bend)))
        all_error=max(all_error,(point(side)-targets[side][f]).length)
# The two upper-arm local X axes are mirrored by the rig, so the same local
# rotation abducts both arms and keeps swinging forearms clear of the thighs.
for f in frames:
    s.frame_set(f)
    for side in sides:
        pb=arm.pose.bones['upper_arm_'+side]
        q=pb.rotation_quaternion.copy()
        q.rotate(Quaternion(Vector((1,0,0)),math.radians(params["arm_clearance"])))
        pb.rotation_quaternion=q
        pb.keyframe_insert(data_path='rotation_quaternion',frame=f)
# Evaluate actual ankle error and sole clearance (not merely desired targets).
err=penetration=drift=0;count=0;prev={};marker_error=0.;marker_step=0.;marker_prev={}
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
    for side in sides:
        h=sole(side);penetration=max(penetration,-h)
        if f in goals[side]:
            p=point(side);g=goals[side][f];err=max(err,(p-g).length);count+=1
            restpoint,anchor,kind=landmarks[side][f]
            foot=arm.pose.bones['foot_'+side]
            marker=arm.matrix_world@foot.matrix@foot.bone.matrix_local.inverted()@restpoint
            marker_error=max(marker_error,(marker-anchor).length)
            if side in marker_prev and marker_prev[side][0]==kind:
                marker_step=max(marker_step,(marker-marker_prev[side][1]).length)
            marker_prev[side]=(kind,marker.copy())
            if side in prev:
                d=p-prev[side];drift=max(drift,Vector((d.x,d.y)).length)
            prev[side]=p.copy()
        else:prev.pop(side,None)
report=dict(frames=len(frames),stance_intervals={k:[[r[0],r[-1]] for r in v] for k,v in intervals.items()},locked_samples=count,max_ankle_target_error_mm=err*1000,max_ankle_horizontal_step_mm=drift*1000,max_penetration_mm=penetration*1000)
report.update(max_landmark_error_mm=marker_error*1000,max_landmark_step_mm=marker_step*1000,max_knee_plane_error_deg=plane_error,max_all_ankle_error_mm=all_error*1000,max_local_leg_rotation_step_deg=max_angular_step)
print(report);(out/'contact-audit.json').write_text(json.dumps(report,indent=2)+'\n')
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'locked.blend'))

if not count or any(report[k]>2 for k in ("max_ankle_target_error_mm","max_landmark_error_mm","max_landmark_step_mm","max_penetration_mm")):
    raise RuntimeError("Contact acceptance gate failed")
