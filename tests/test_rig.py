import json
import tempfile
import unittest
from pathlib import Path
from studio.spec import load_v2, SpecError

class RigTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for f in Path("projects/rig-demo").glob("*.json"):
            (self.root/f.name).write_bytes(f.read_bytes())
    def edit(self,name,fn):
        p=self.root/(name+".json")
        d=json.loads(p.read_text()); fn(d); p.write_text(json.dumps(d))
    def load(self):
        return load_v2(self.root/"production.json")
    def rig(self,fn):
        self.edit("assets",lambda d:fn(d["assets"][0]["rig"]))
    def test_valid(self):
        d,a=self.load()
        self.assertEqual(len(a["assets"][0]["rig"]["bones"]),4)
    def test_zero_length(self):
        self.rig(lambda r:r["bones"][0].update(tail=r["bones"][0]["head"]))
        with self.assertRaisesRegex(SpecError,"zero length"):self.load()
    def test_bone_cycle(self):
        self.rig(lambda r:r["bones"][0].update(parent="fore_l"))
        with self.assertRaisesRegex(SpecError,"cyclic bone"):self.load()
    def test_chain_length(self):
        self.rig(lambda r:r["ik"][0].update(chain_length=3))
        with self.assertRaisesRegex(SpecError,"invalid or overlapping"):self.load()
    def test_fk_ik_conflict(self):
        self.rig(lambda r:r["clips"][0]["tracks"][1].update(bone="upper_l"))
        with self.assertRaisesRegex(SpecError,"conflicts with IK"):self.load()
    def test_motion_overrun(self):
        self.edit("production",lambda d:d["shots"][0]["motions"][0].update(start_frame=2))
        with self.assertRaisesRegex(SpecError,"motion exceeds shot"):self.load()
    def test_invalid_limits(self):
        self.rig(lambda r:r["bones"][2].update(limit_min_deg=[180,180,180]))
        with self.assertRaisesRegex(SpecError,"invalid joint limits"):self.load()
