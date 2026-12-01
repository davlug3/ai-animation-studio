import json
import tempfile
import unittest
from pathlib import Path
from studio.spec import load_v2, SpecError

class SkinTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for f in Path("projects/humanoid-demo").glob("*.json"):
            (self.root/f.name).write_bytes(f.read_bytes())
    def edit(self,fn):
        p=self.root/"assets.json"
        d=json.loads(p.read_text());fn(d["assets"][0]["skins"][0]);p.write_text(json.dumps(d))
    def load(self):
        return load_v2(self.root/"production.json")
    def test_valid(self):
        _,a=self.load()
        self.assertEqual(len(a["assets"][0]["rig"]["bones"]),16)
    def test_weights(self):
        self.edit(lambda s:s["weights"][0][0].update(weight=.2))
        with self.assertRaisesRegex(SpecError,"sum to one"):self.load()
    def test_unknown_bone(self):
        self.edit(lambda s:s["weights"][0][0].update(bone="missing"))
        with self.assertRaisesRegex(SpecError,"skin bone"):self.load()
    def test_faces(self):
        self.edit(lambda s:s["faces"][0].__setitem__(0,999999))
        with self.assertRaisesRegex(SpecError,"face indices"):self.load()
    def test_missing_weights(self):
        self.edit(lambda s:s["weights"].pop())
        with self.assertRaisesRegex(SpecError,"one weight list"):self.load()
