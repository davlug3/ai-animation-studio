"""Create a forward-travel test with synchronized foot contacts."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from studio.locomotion import gait
a=json.loads((root/'projects/locomotion-demo/assets.json').read_text())
d=json.loads((root/'projects/locomotion-demo/production.json').read_text())
r,feet,contacts=gait(49,24,.24)
rig=a['assets'][0]['rig']
for b in rig['bones']:
    if b['id'].startswith('foot_'): b['inherit_rotation']=False
rig['clips'].append(dict(id='travel',frames=49,tracks=[dict(control='ankle_'+s,keys=keys) for s,keys in feet.items()]))
s=d['shots'][0]
s['frames']=49;s['motions']=[dict(instance='hero',clip='travel',start_frame=1)]
s['animation']=[dict(instance='hero',keys=r)]
s['camera']['keys'][-1]['frame']=49
s['camera']['keys'][-1]['target']=[0,r[-1]['location'][1],1.05]
s['camera']['keys'][-1]['location']=[3,-5+r[-1]['location'][1],2.3]
out=root/'projects/travel-demo';out.mkdir(exist_ok=True)
for name,obj in [('assets',a),('production',d)]:
    (out/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
