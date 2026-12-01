"""Build a foot-target driven walking demo in asset-local coordinates."""
import json, math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
a=json.loads((root/'projects/humanoid-demo/assets.json').read_text())
d=json.loads((root/'projects/humanoid-demo/production.json').read_text())
rig=a['assets'][0]['rig']
rig['ik']=[dict(id='ankle_'+side,bone='shin_'+side,chain_length=2,target=[sign*.14,0,.10],pole=[sign*.14,-1,.49]) for side,sign in [('l',-1),('r',1)]]
def clip(name,frames,stride,lift,stance):
    tracks=[]
    for side,sign,offset in [('l',-1,0),('r',1,.5)]:
        keys=[]; arms=[]
        for f in range(1,frames+1):
            phase=((f-1)/(frames-1)+offset)%1
            if phase<stance:
                y=-stride/2+stride*phase/stance; z=.1
            else:
                t=(phase-stance)/(1-stance)
                y=stride/2-stride*t; z=.1+lift*math.sin(math.pi*t)
            keys.append(dict(frame=f,location=[sign*.14,y,z]))
            arms.append(dict(frame=f,rotation_deg=[0,0,18*math.cos(2*math.pi*phase) if stride else 0]))
        tracks.extend([dict(control='ankle_'+side,keys=keys),dict(bone='upper_arm_'+side,keys=arms)])
    return dict(id=name,frames=frames,tracks=tracks)
rig['clips'] += [clip('idle',13,0,0,.6),clip('walk',25,.28,.08,.6),clip('run',17,.36,.14,.45)]
d['resolution']=[320,180];d['render']=dict(samples=4,denoise=False)
d['shots']=d['shots'][:1]
s=d['shots'][0];s['frames']=45;s['camera']['keys'][-1]['frame']=45
s['motions']=[dict(instance='hero',clip='idle',start_frame=1),dict(instance='hero',clip='walk',start_frame=9),dict(instance='hero',clip='run',start_frame=29)]
# Treadmill test: root is stationary; world-space planted feet are not claimed.
out=root/'projects/locomotion-demo';out.mkdir(exist_ok=True)
for name,data in [('assets',a),('production',d)]:
    (out/(name+'.json')).write_text(json.dumps(data,indent=2)+'\n')
