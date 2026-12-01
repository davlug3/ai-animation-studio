import math, unittest
from studio.foot_roll import HEEL, FORE, rotate, correction, rocker, walking

class FootRollTests(unittest.TestCase):
    def test_pivot_preservation(self):
        for deg in range(-12,23):
            a=math.radians(deg)
            y,z=HEEL if a<0 else FORE
            ry,rz=rotate(y,z,a);dy,dz=correction(a)
            self.assertAlmostEqual(y,ry+dy)
            self.assertAlmostEqual(z,rz+dz)
    def test_no_penetration(self):
        for i in range(100):
            a,_=rocker(i/100);_,dz=correction(a)
            for y,z in (HEEL,FORE):
                self.assertGreaterEqual(.1+rotate(y,z,a)[1]+dz,-1e-9)
    def test_cycle_continuity(self):
        self.assertAlmostEqual(rocker(0)[0],rocker(1)[0])
    def test_contact_anchors(self):
        r,feet,rolls,contacts=walking()
        for side in feet:
            prev=None
            for root,k,rot,contact in zip(r,feet[side],rolls[side],contacts[side]):
                a=math.radians(rot["rotation_deg"][0])
                y,z=HEEL if contact=="heel" else FORE if contact=="fore" else (0,-.1)
                ry,rz=rotate(y,z,a)
                point=(root["location"][1]+k["location"][1]+ry,root["location"][2]+k["location"][2]+rz)
                if contact!="swing":
                    self.assertAlmostEqual(point[1],0)
                    if prev and prev[0]==contact:self.assertAlmostEqual(point[0],prev[1])
                prev=(contact,point[0])
