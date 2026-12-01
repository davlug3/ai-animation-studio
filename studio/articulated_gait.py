"""Contact-preserving articulated shoe and coordinated walking prototype."""
import math
from .foot_roll import rocker, rotate, HEEL
from .locomotion import gait

BALL=(-.12,-.10)

def plan(frames=49,cycle=24,stride=.24,stance=.65):
    roots,feet,_=gait(frames,cycle,stride,stance)
    tracks={}
    def key(name,i,value):
        tracks.setdefault(name,[]).append(dict(frame=i+1,rotation_deg=value))
    contacts={"l":[],"r":[]}
    for i,r in enumerate(roots):
        phase=2*math.pi*i/cycle
        sway=.018*math.sin(phase)
        r["location"][0]=sway
        key("pelvis",i,[0,3*math.sin(phase),2*math.cos(phase)])
        key("spine",i,[0,-5*math.sin(phase),-4*math.cos(phase)])
        key("head",i,[0,2*math.sin(phase),2*math.cos(phase)])
        for side,sign,offset in (("l",-1,0.),("r",1,.5)):
            p=(i/cycle+offset)%1
            a,contact=rocker(p,stance)
            y,z=HEEL if a<0 else BALL
            ry,rz=rotate(y,z,a)
            k=feet[side][i]["location"]
            k[0]-=sway;k[1]+=y-ry;k[2]+=z-rz
            key("foot_"+side,i,[math.degrees(a),0,0])
            key("toe_"+side,i,[math.degrees(max(0,a)),0,0])
            key("upper_arm_"+side,i,[0,0,12*math.cos(2*math.pi*p)])
            key("forearm_"+side,i,[0,0,5+4*math.sin(2*math.pi*p)])
            contacts[side].append(contact)
    return roots,feet,tracks,contacts
