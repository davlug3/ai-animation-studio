"""Baseline diagnostics for the travel demo. Run inside Blender.
Sole marker is the lowest rest-mesh vertex in the authored shoe; it is a
point proxy, not a complete contact patch. Ground penetration uses all vertices.
"""
import bpy, json, math, sys
from pathlib import Path
s=bpy.context.scene
arm=bpy.data.objects["hero.rig"]
shoes={side:bpy.data.objects["hero.shoe_"+side+".mesh"] for side in ("l","r")}
markers={side:min(ob.data.vertices,key=lambda v:v.co.z).index for side,ob in shoes.items()}
records=[]; previous={}; anchors={}; metrics={side:dict(ankle_error_mm=0.,sole_penetration_mm=0.,stance_marker_step_mm=0.,stance_marker_drift_mm=0.,stance_marker_height_mm=0.,stance_frames=0,stance_rotation_step_deg=0.,bone_length_error_mm=0.) for side in shoes}
prev_rot={}; max_angular={}
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    row={"frame":f}
    for b in arm.pose.bones:
        q=b.matrix.to_quaternion()
        if b.name in prev_rot:
            angle=math.degrees(prev_rot[b.name].rotation_difference(q).angle)
            angle=min(angle,360-angle)
            max_angular[b.name]=max(max_angular.get(b.name,0.),angle)
        prev_rot[b.name]=q
    for side,ob in shoes.items():
        target=bpy.data.objects["hero.ik.ankle_"+side].matrix_world.translation
        actual=arm.matrix_world @ arm.pose.bones["shin_"+side].tail
        grounded=abs(target.z-.1)<1e-5
        ev=ob.evaluated_get(dg); mesh=ev.to_mesh()
        try:
            verts=[ev.matrix_world@v.co for v in mesh.vertices]
            low=min(v.z for v in verts)
            marker=verts[markers[side]]
        finally:ev.to_mesh_clear()
        q=ev.matrix_world.to_quaternion()
        m=metrics[side]
        error=(actual-target).length*1000
        penetration=max(0.,-low)*1000
        m["ankle_error_mm"]=max(m["ankle_error_mm"],error)
        m["sole_penetration_mm"]=max(m["sole_penetration_mm"],penetration)
        for name in ("thigh_","shin_","foot_"):
            b=arm.pose.bones[name+side]
            m["bone_length_error_mm"]=max(m["bone_length_error_mm"],abs((b.tail-b.head).length-b.bone.length)*1000)
        if grounded:
            m["stance_frames"]+=1
            m["stance_marker_height_mm"]=max(m["stance_marker_height_mm"],abs(marker.z)*1000)
            if side not in previous or not previous[side][0]:
                anchors[side]=marker.copy()
            else:
                m["stance_marker_step_mm"]=max(m["stance_marker_step_mm"],(marker-previous[side][1]).length*1000)
                a=math.degrees(q.rotation_difference(previous[side][2]).angle)
                m["stance_rotation_step_deg"]=max(m["stance_rotation_step_deg"],min(a,360-a))
            m["stance_marker_drift_mm"]=max(m["stance_marker_drift_mm"],(marker-anchors[side]).length*1000)
        previous[side]=(grounded,marker.copy(),q)
        row[side]=dict(stance=grounded,ankle_error_mm=error,lowest_sole_mm=low*1000,marker_mm=[v*1000 for v in marker])
    records.append(row)
report=dict(frames=len(records),fps=s.render.fps,metrics=metrics,max_bone_rotation_deg_per_frame=max_angular,records=records)
out=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else Path("motion-audit.json")
out.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({k:v for k,v in report.items() if k!="records"},indent=2))
