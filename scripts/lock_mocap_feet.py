"""Prototype contact-aware two-bone IK, preserving captured upper-body animation."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;hero=bpy.data.objects['hero'];arm=bpy.data.objects['hero.rig']
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
frames=list(range(s.frame_start,s.frame_end+1));sides=('l','r')
def sole(side):
    dg=bpy.context.evaluated_depsgraph_get();vs=[]
    for prefix in ('shoe_','toe_mesh_'):
        ob=bpy.data.objects['hero.'+prefix+side].evaluated_get(dg);mesh=ob.to_mesh()
        try:vs.extend(ob.matrix_world@v.co for v in mesh.vertices)
        finally:ob.to_mesh_clear()
    return min(v.z for v in vs)
def point(side):return arm.matrix_world@arm.pose.bones['foot_'+side].head
samples={}
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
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
# World-space anchors use mean ankle position; preserve foot pitch and
# use each frame's sole offset to keep the rolling geometry above floor.
goals={side:{} for side in sides}
for side in sides:
    for run in intervals[side]:
        anchor=sum((samples[f][side][0] for f in run),Vector())/len(run)
        for f in run:
            p,h,_=samples[f][side]
            goals[side][f]=Vector((anchor.x,anchor.y,p.z-h))
# Lower the pelvis only where needed to bring locked ankle goals within reach.
roots={}
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
    drop=0.
    for side in sides:
        if f not in goals[side]:continue
        hip=arm.matrix_world@arm.pose.bones['thigh_'+side].head
        delta=hip-goals[side][f]
        reach=(arm.data.bones['thigh_'+side].length+arm.data.bones['shin_'+side].length)*.995
        horizontal=delta.x**2+delta.y**2
        drop=max(drop,delta.z-math.sqrt(max(0.,reach**2-horizontal)))
    roots[f]=(hero.location.copy(),max(0.,drop))
for f in frames:
    s.frame_set(f)
    # Spread necessary adjustments across adjacent swing frames.
    drop=max(roots[g][1]*max(0,1-abs(f-g)/4) for g in frames)
    hero.location=roots[f][0]-Vector((0,0,drop))
    hero.keyframe_insert(data_path='location',frame=f)
controls={}
for side in sides:
    o=bpy.data.objects.new('mocap_contact_'+side,None);s.collection.objects.link(o)
    c=arm.pose.bones['shin_'+side].constraints.new('IK');c.target=o;c.chain_count=2;c.use_stretch=False;c.iterations=100
    controls[side]=(o,c)
    for name in ('thigh_','shin_'):arm.pose.bones[name+side].ik_stretch=0
for f in frames:
    s.frame_set(f)
    for side,(o,c) in controls.items():
        p,h,q=samples[f][side];g=goals[side].get(f)
        o.location=g if g is not None else p+Vector((0,0,max(0.,.005-h)))
        o.keyframe_insert(data_path='location',frame=f)
        c.influence=1
        c.keyframe_insert(data_path='influence',frame=f)
    bpy.context.view_layer.update()
# Evaluate actual ankle error and sole clearance (not merely desired targets).
err=penetration=drift=0;count=0;prev={}
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
    for side in sides:
        h=sole(side);penetration=max(penetration,-h)
        if f in goals[side]:
            p=point(side);g=goals[side][f];err=max(err,(p-g).length);count+=1
            if side in prev:
                d=p-prev[side];drift=max(drift,Vector((d.x,d.y)).length)
            prev[side]=p.copy()
        else:prev.pop(side,None)
report=dict(frames=len(frames),stance_intervals={k:[[r[0],r[-1]] for r in v] for k,v in intervals.items()},locked_samples=count,max_ankle_target_error_mm=err*1000,max_ankle_horizontal_step_mm=drift*1000,max_penetration_mm=penetration*1000)
print(report);(out/'contact-audit.json').write_text(json.dumps(report,indent=2)+'\n')
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'locked.blend'))

if not count or any(report[k]>2 for k in ("max_ankle_target_error_mm","max_ankle_horizontal_step_mm","max_penetration_mm")):
    raise RuntimeError("Contact acceptance gate failed")
