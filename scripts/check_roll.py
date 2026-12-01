"""Evaluate actual shoe vertices, active contact anchors and IK at each frame."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene; arm=bpy.data.objects["hero.rig"]
args=sys.argv[sys.argv.index("--")+1:]
contacts=json.loads(Path(args[0]).read_text())
metrics={k:0. for k in ("penetration_mm","height_mm","step_mm","drift_mm","ik_mm")}
prev={};anchors={}; rows=[]
for f in range(1,s.frame_end+1):
    s.frame_set(f);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for side in ("l","r"):
        ob=bpy.data.objects["hero.shoe_"+side+".mesh"]; ev=ob.evaluated_get(dg)
        mesh=ev.to_mesh()
        try: verts=[ev.matrix_world@v.co for v in mesh.vertices]
        finally:ev.to_mesh_clear()
        contact=contacts[side][f-1]
        # Shoe-local bottom-edge markers: heel +Y, forefoot -Y.
        y=.13 if contact=="heel" else -.13 if contact=="fore" else 0
        p=ev.matrix_world@Vector((0,y,-.065))
        target=bpy.data.objects["hero.ik.ankle_"+side].matrix_world.translation
        actual=arm.matrix_world@arm.pose.bones["shin_"+side].tail
        penetration=max(0.,-min(v.z for v in verts))*1000
        error=(actual-target).length*1000
        metrics["penetration_mm"]=max(metrics["penetration_mm"],penetration)
        metrics["ik_mm"]=max(metrics["ik_mm"],error)
        if contact!="swing":
            metrics["height_mm"]=max(metrics["height_mm"],abs(p.z)*1000)
            if side in prev and prev[side][0]==contact:
                metrics["step_mm"]=max(metrics["step_mm"],(p-prev[side][1]).length*1000)
            else: anchors[side]=p.copy()
            metrics["drift_mm"]=max(metrics["drift_mm"],(p-anchors[side]).length*1000)
        prev[side]=(contact,p.copy())
        rows.append(dict(frame=f,side=side,contact=contact,marker=list(p),penetration_mm=penetration,ik_mm=error))
print(json.dumps(metrics,indent=2))
Path(args[1]).write_text(json.dumps(dict(metrics=metrics,records=rows),indent=2)+"\n")
assert all(metrics[k]<=v for k,v in dict(penetration_mm=2,height_mm=2,step_mm=2,drift_mm=5,ik_mm=2).items()),metrics
