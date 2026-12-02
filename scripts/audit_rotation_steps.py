"""Measure evaluated quaternion steps, separating bone direction from twist."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;a=bpy.data.objects['hero.rig'];prev={};rows=[]
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f);bpy.context.view_layer.update()
    for b in a.pose.bones:
        if not b.name.startswith(('thigh_','shin_','foot_')):continue
        q=b.matrix.to_quaternion();local=b.rotation_quaternion.copy();direction=(b.tail-b.head).normalized()
        if b.name in prev:
            pq,pl,pd=prev[b.name]
            def angle(x,y):
                return math.degrees(2*math.acos(min(1,abs(x.dot(y)))))
            rows.append(dict(frame=f,bone=b.name,world_deg=angle(pq,q),local_deg=angle(pl,local),direction_deg=math.degrees(pd.angle(direction))))
        prev[b.name]=(q,local,direction)
out=Path(sys.argv[sys.argv.index('--')+1]);out.write_text(json.dumps(rows,indent=2)+'\n')
for k in ('world_deg','local_deg','direction_deg'):
    print(k,sorted(rows,key=lambda r:r[k],reverse=True)[:5])
