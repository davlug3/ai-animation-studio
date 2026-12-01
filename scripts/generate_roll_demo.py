"""Generate flat-soled rigid shoes with heel and forefoot rolling contacts."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from studio.foot_roll import walking
a=json.loads((root/'projects/travel-demo/assets.json').read_text())
d=json.loads((root/'projects/travel-demo/production.json').read_text())
asset=a['assets'][0];rig=asset['rig']
# Flat bottom exactly Z=0; bevel above sole would change contact geometry.
for p in asset['parts']:
    if p['id'].startswith('shoe_'):
        p['primitive']='cube';p['transform']['location'][2]=.065
        p['transform']['scale']=[.14,.26,.13]
        p['bevel']=0
# Bone rest X axis is checked by the Blender audit; local X pitch rotates about ankle.
roots,feet,rolls,contacts=walking()
rig['clips'].append(dict(id='roll_walk',frames=49,tracks=[
    dict(control='ankle_'+side,keys=feet[side]) for side in feet]+[
    dict(bone='foot_'+side,keys=rolls[side]) for side in rolls]))
s=d['shots'][0];s['motions']=[dict(instance='hero',clip='roll_walk',start_frame=1)]
s['animation']=[dict(instance='hero',keys=roots)]
out=root/'projects/roll-demo';out.mkdir(exist_ok=True)
for name,obj in [('assets',a),('production',d),('contacts',contacts)]:
    (out/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
