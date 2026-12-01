"""Generate shaped two-segment shoes and coordinated walking."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from studio.articulated_gait import plan
a=json.loads((root/'projects/roll-demo/assets.json').read_text())
d=json.loads((root/'projects/roll-demo/production.json').read_text())
asset=a['assets'][0];rig=asset['rig']
asset['parts']=[p for p in asset['parts'] if not p['id'].startswith('shoe_')]
def shoe(id,bone,x,outline,height):
    # Closed tapered extrusion; sole stays planar, upper slopes inward.
    n=len(outline)
    vertices=[[x+dx,y,0] for dx,y in outline]+[[x+dx*.85,y,height] for dx,y in outline]
    faces=[list(reversed(range(n))),list(range(n,2*n))]
    faces += [[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]
    asset['skins'].append(dict(id=id,material='shoe',vertices=vertices,faces=faces,weights=[[dict(bone=bone,weight=1)] for _ in vertices]))
for side,sign in [('l',-1),('r',1)]:
    x=sign*.14
    # The mechanical toe hinge is on the sole, at the ball contact line.
    rig['bones'].append(dict(id='toe_'+side,head=[x,-.12,0],tail=[x,-.195,0],parent='foot_'+side))
    shoe('shoe_'+side,'foot_'+side,x,[(-.055,-.12),(.055,-.12),(.065,-.02),(.05,.065),(-.05,.065),(-.065,-.02)],.105)
    shoe('toe_mesh_'+side,'toe_'+side,x,[(-.055,-.12),(-.035,-.195),(.035,-.195),(.055,-.12)],.055)
roots,feet,tracks,contacts=plan()
rig['clips'].append(dict(id='articulated_walk',frames=49,tracks=[dict(control='ankle_'+s,keys=k) for s,k in feet.items()]+[dict(bone=b,keys=k) for b,k in tracks.items()]))
s=d['shots'][0];s['motions']=[dict(instance='hero',clip='articulated_walk',start_frame=1)]
s['animation']=[dict(instance='hero',keys=roots)]
out=root/'projects/articulated-demo';out.mkdir(exist_ok=True)
for name,obj in [('assets',a),('production',d),('contacts',contacts)]:
    (out/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
