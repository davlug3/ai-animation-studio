import unittest,math
from studio.articulated_gait import plan,BALL
from studio.foot_roll import HEEL,rotate

class ArticulatedTests(unittest.TestCase):
    def test_contacts(self):
        roots,feet,tracks,contacts=plan()
        for side in feet:
            prev=None
            for r,k,rot,c in zip(roots,feet[side],tracks['foot_'+side],contacts[side]):
                a=math.radians(rot['rotation_deg'][0])
                y,z=HEEL if c=='heel' else BALL if c=='fore' else (0,-.1)
                ry,rz=rotate(y,z,a)
                point=(r['location'][0]+k['location'][0],r['location'][1]+k['location'][1]+ry,r['location'][2]+k['location'][2]+rz)
                if c!='swing':
                    self.assertAlmostEqual(point[2],0)
                    if prev and prev[0]==c:
                        for x,y in zip(point,prev[1]):self.assertAlmostEqual(x,y)
                prev=(c,point)
    def test_toe_axes(self):
        _,_,tracks,_=plan()
        for side in ('l','r'):
            for f,t in zip(tracks['foot_'+side],tracks['toe_'+side]):
                self.assertEqual(t['rotation_deg'][0],max(0,f['rotation_deg'][0]))
