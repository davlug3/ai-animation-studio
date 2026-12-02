"""Improve walking posture using explicit anatomical axes and relaxed arm poses."""
import json, math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
a=json.loads((root/'projects/articulated-demo/assets.json').read_text())
d=json.loads((root/'projects/articulated-demo/production.json').read_text())
rig=a['assets'][0]['rig']
# For these A-pose arm bones a zero roll gives local X along their frontal
# bending plane and local Z approximately forward. Validate in Blender.
for b in rig['bones']:
    if b['id'].startswith(('upper_arm_','forearm_')): b['roll_deg']=0
clip=next(c for c in rig['clips'] if c['id']=='articulated_walk')
# With the default rest axes measured in Blender, local X is approximately
# forward for arm bones. Rotate around it to lower the arms.
for t in clip['tracks']:
    b=t.get('bone','')
    if b.startswith('upper_arm_'):
        sign=-1 if b.endswith('_l') else 1
        for k in t['keys']:
            phase=2*math.pi*(k['frame']-1)/24
            k['rotation_deg']=[sign*48,0,sign*10*math.cos(phase)]
    elif b.startswith('forearm_'):
        for k in t['keys']:k['rotation_deg']=[0,0,8]
# Raise pelvis 18 mm while maintaining the authored world ankle trajectory.
# Do not assume the longer reach is feasible; evaluated IK audit is the gate.
for k in d['shots'][0]['animation'][0]['keys']:k['location'][2]+=.018
for t in clip['tracks']:
    if 'control' in t:
        for k in t['keys']:k['location'][2]-=.018
out=root/'projects/posture-demo';out.mkdir(exist_ok=True)
for n,o in [('assets',a),('production',d),('contacts',json.loads((root/'projects/articulated-demo/contacts.json').read_text()))]:
    (out/(n+'.json')).write_text(json.dumps(o,indent=2)+'\n')
