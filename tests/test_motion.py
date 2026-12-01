import unittest
from studio.motion import sequence,validate_sequence
from studio.locomotion import gait
from studio.spec import require,SpecError

class MotionTests(unittest.TestCase):
    def test_overlap(self):
        def clip(value):
            return dict(frames=5,tracks=[dict(bone="arm",keys=[dict(frame=1,rotation_deg=[value,0,0])])])
        clips={"a":clip(0),"b":clip(90)}
        seq=[dict(clip="a",start_frame=1),dict(clip="b",start_frame=3)]
        validate_sequence(seq,clips,require,"test")
        values=[p[("bone","arm")][0] for _,p in sequence(seq,clips,{("bone","arm"):(0,0,0)},7)]
        self.assertEqual(values,[0,0,0,45,90,90,90])
    def test_stance(self):
        root,feet,contacts=gait(49,24,.24)
        for side in feet:
            for i in range(1,len(root)):
                if contacts[side][i] and contacts[side][i-1]:
                    self.assertAlmostEqual(root[i]["location"][1]+feet[side][i]["location"][1],root[i-1]["location"][1]+feet[side][i-1]["location"][1],places=9)
                self.assertGreaterEqual(root[i]["location"][2]+feet[side][i]["location"][2],.1-1e-9)
        self.assertLess(root[-1]["location"][1],-.7)
