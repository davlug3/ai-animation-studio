"""Generate a lightweight, stylized humanoid with explicit skin weights."""
import json
import math
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=root/"projects/humanoid-demo"
out.mkdir(exist_ok=True)
bones=[]
def bone(id,head,tail,parent=None):
    b=dict(id=id,head=head,tail=tail)
    if parent:b["parent"]=parent
    bones.append(b)
bone("pelvis",[0,0,.88],[0,0,1.04])
bone("spine",[0,0,1.04],[0,0,1.38],"pelvis")
bone("neck",[0,0,1.38],[0,0,1.53],"spine")
bone("head",[0,0,1.53],[0,0,1.8],"neck")
for side,sign in (("l",-1),("r",1)):
    bone("upper_arm_"+side,[sign*.22,0,1.36],[sign*.52,0,1.20],"spine")
    bone("forearm_"+side,[sign*.52,0,1.20],[sign*.76,0,1.06],"upper_arm_"+side)
    bone("hand_"+side,[sign*.76,0,1.06],[sign*.86,0,1.01],"forearm_"+side)
    bone("thigh_"+side,[sign*.12,0,.91],[sign*.14,-.035,.49],"pelvis")
    bone("shin_"+side,[sign*.14,-.035,.49],[sign*.14,0,.10],"thigh_"+side)
    bone("foot_"+side,[sign*.14,0,.10],[sign*.14,-.17,.06],"shin_"+side)
def weights(*pairs):
    return [dict(bone=b,weight=w) for b,w in pairs if w>0]
skins=[]
def tube(id,material,rings,axis):
    # Ring centers and radii are authored in asset-space. End caps close each component.
    vertices=[]; ws=[]; faces=[]; sides=16
    for c,rx,ry,w in rings:
        for j in range(sides):
            a=2*math.pi*j/sides
            v=list(c)
            if axis=="z":v[0]+=rx*math.cos(a);v[1]+=ry*math.sin(a)
            else:v[1]+=rx*math.cos(a);v[2]+=ry*math.sin(a)
            vertices.append(v);ws.append(w)
    for i in range(len(rings)-1):
        for j in range(sides):
            k=(j+1)%sides
            faces.append([i*sides+j,i*sides+k,(i+1)*sides+k,(i+1)*sides+j])
    faces.extend([list(reversed(range(sides))),list(range((len(rings)-1)*sides,len(rings)*sides))])
    # Correct winding for negatively directed and descending tubes.
    direction= rings[-1][0][2 if axis=="z" else 0]-rings[0][0][2 if axis=="z" else 0]
    if direction<0:faces=[list(reversed(f)) for f in faces]
    skins.append(dict(id=id,material=material,vertices=vertices,faces=faces,weights=ws))
tube("torso","cloth",[
    ([0,0,.89],.19,.13,weights(("pelvis",1))),
    ([0,0,1.01],.18,.12,weights(("pelvis",.65),("spine",.35))),
    ([0,0,1.16],.20,.125,weights(("spine",1))),
    ([0,0,1.32],.25,.14,weights(("spine",1))),
    ([0,0,1.39],.11,.095,weights(("spine",.8),("neck",.2)))],"z")
for side,s in (("l",-1),("r",1)):
    u="upper_arm_"+side; f="forearm_"+side; h="hand_"+side
    tube("arm_"+side,"cloth",[
      ([s*.23,0,1.36],.075,.08,weights((u,1))),
      ([s*.40,0,1.27],.065,.07,weights((u,1))),
      ([s*.48,0,1.22],.06,.06,weights((u,.75),(f,.25))),
      ([s*.52,0,1.20],.06,.06,weights((u,.5),(f,.5))),
      ([s*.56,0,1.18],.06,.06,weights((u,.25),(f,.75))),
      ([s*.74,0,1.07],.045,.045,weights((f,1)))],"x")
    t="thigh_"+side; k="shin_"+side
    tube("leg_"+side,"pants",[
      ([s*.12,0,.91],.095,.10,weights((t,1))),
      ([s*.13,-.02,.70],.085,.085,weights((t,1))),
      ([s*.14,-.03,.54],.065,.07,weights((t,.8),(k,.2))),
      ([s*.14,-.035,.49],.06,.065,weights((t,.5),(k,.5))),
      ([s*.14,-.03,.44],.06,.065,weights((t,.2),(k,.8))),
      ([s*.14,0,.14],.045,.05,weights((k,1)))],"z")
def part(id,loc,scale,material,bone=None):
    p=dict(id=id,primitive="sphere",material=material,transform=dict(location=loc,scale=scale))
    if bone:p["bone"]=bone
    return p
parts=[part("head",[0,0,1.66],[.25,.23,.31],"skin","head"),part("neck",[0,0,1.46],[.11,.11,.18],"skin","neck")]
for side,s in (("l",-1),("r",1)):
    parts += [part("hand_"+side,[s*.81,0,1.04],[.13,.09,.10],"skin","hand_"+side),
              part("shoe_"+side,[s*.14,-.065,.065],[.14,.26,.13],"shoe","foot_"+side),
              part("eye_"+side,[s*.05,-.105,1.69],[.035,.025,.035],"shoe","head")]
def track(b,poses):
    return dict(bone=b,keys=[dict(frame=f,rotation_deg=p) for f,p in poses])
clip=dict(id="greet",frames=16,tracks=[
    track("forearm_l",[(1,[0,0,0]),(8,[0,0,65]),(16,[0,0,0])]),
    track("upper_arm_l",[(1,[0,0,0]),(8,[0,0,20]),(16,[0,0,0])]),
    track("head",[(1,[0,0,0]),(8,[8,0,12]),(16,[0,0,0])]),
    track("spine",[(1,[0,0,0]),(8,[0,0,5]),(16,[0,0,0])])])
a=json.loads((root/"projects/schema-demo/assets.json").read_text())
a["materials"] += [dict(id=id,base_color=color,metallic=0,roughness=.6) for id,color in [
    ("cloth",[.08,.32,.42]),("pants",[.06,.09,.15]),("skin",[.53,.29,.17]),("shoe",[.025,.025,.035])]]
a["assets"][0]=dict(id="humanoid",kind="procedural",license="Original project asset",parts=parts,skins=skins,rig=dict(bones=bones,clips=[clip]))
d=json.loads((root/"projects/schema-demo/production.json").read_text())
d["resolution"]=[480,270];d["render"]=dict(samples=8,denoise=False)
for scene in d["scenes"]:
    scene["instances"][0]["asset"]="humanoid"
for shot in d["shots"]:
    shot["frames"]=16
    shot["animation"]=[]
    shot["camera"]["keys"][-1]["frame"]=16
    shot["motions"]=[dict(instance="hero",clip="greet",start_frame=1)]
for name,obj in [("assets",a),("production",d)]:
    (out/(name+".json")).write_text(json.dumps(obj,indent=2)+"\n")
