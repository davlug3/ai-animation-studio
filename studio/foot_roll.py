"""Rigid heel/forefoot rocker on flat ground; +X pitch, forward -Y."""
import math
from .locomotion import smooth

# Shoe contact offsets in asset coordinates relative to the ankle.
HEEL=(.065,-.10)
FORE=(-.195,-.10)

def rotate(y,z,angle):
    c,s=math.cos(angle),math.sin(angle)
    return c*y-s*z,s*y+c*z

def rocker(phase,stance=.65):
    """Heel strike, loading, flat support, terminal rise, swing."""
    if phase<.12:
        return math.radians(-12*(1-smooth(phase/.12))),"heel"
    if phase<.45:
        return 0.,"flat"
    if phase<=stance:
        return math.radians(22*smooth((phase-.45)/(stance-.45))),"fore"
    t=(phase-stance)/(1-stance)
    return math.radians(22-34*smooth(t)),"swing"

def correction(angle):
    # Translate the ankle so the active end of a flat sole stays fixed.
    y,z=HEEL if angle<0 else FORE
    ry,rz=rotate(y,z,angle)
    return y-ry,z-rz

def walking(frames=49,cycle=24,stride=.24,stance=.65,lift=.08):
    from .locomotion import gait
    roots,feet,_=gait(frames,cycle,stride,stance,lift)
    rolls={"l":[],"r":[]}; contacts={"l":[],"r":[]}
    for side,offset in (("l",0.),("r",.5)):
        for i,k in enumerate(feet[side]):
            phase=(i/cycle+offset)%1
            angle,contact=rocker(phase,stance)
            dy,dz=correction(angle)
            k["location"][1]+=dy;k["location"][2]+=dz
            rolls[side].append(dict(frame=i+1,rotation_deg=[math.degrees(angle),0,0]))
            contacts[side].append(contact)
    return roots,feet,rolls,contacts
