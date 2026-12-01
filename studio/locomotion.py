"""Plan straight-line locomotion with stationary stance ankles on a flat floor.

Coordinates: Blender Z-up, character forward is -Y. This planner is independent
of Blender and operates in metres. It generates a root track and foot IK tracks;
no physics or balance solution is implied.
"""
import math

def smooth(t):
    return t*t*(3-2*t)

def gait(frames, cycle, stride, stance=.65, lift=.08, hip_drop=.045):
    if frames<2 or cycle<4 or stride<=0 or not .5<=stance<1 or lift<0:
        raise ValueError("invalid walking parameters")
    # Travel per frame matches backward movement of the stance foot in root space.
    speed=stride/(cycle*stance)
    root=[]; feet={"l":[],"r":[]}; contacts={"l":[],"r":[]}
    for n in range(frames):
        y=-speed*n
        # Keep leg reach within range, with gentle twice-per-cycle vertical bob.
        z=-hip_drop+.008*math.cos(4*math.pi*n/cycle)
        root.append(dict(frame=n+1,location=[0,y,z]))
        for side,sign,offset in (("l",-1,0.),("r",1,.5)):
            phase=(n/cycle+offset)%1
            grounded=phase<=stance
            if grounded:
                local_y=-stride/2+stride*phase/stance
                height=0.
            else:
                t=(phase-stance)/(1-stance)
                local_y=stride/2-stride*smooth(t)
                height=lift*math.sin(math.pi*t)**2
            feet[side].append(dict(frame=n+1,location=[sign*.14,local_y,.10+height-z]))
            contacts[side].append(grounded)
    return root,feet,contacts
