import json
import tempfile
import unittest
from pathlib import Path
from studio.spec import load_v2, SpecError

class VersionTwoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for f in Path('projects/schema-demo').glob('*.json'):
            (self.root/f.name).write_bytes(f.read_bytes())
        self.path=self.root/'production.json'
    def modify(self,name,fn):
        p=self.root/name
        d=json.loads(p.read_text()); fn(d); p.write_text(json.dumps(d))
    def test_valid(self):
        d,a=load_v2(self.path)
        self.assertEqual(len(d['scenes']),2)
        self.assertEqual(len(a['assets']),2)
    def test_missing_asset(self):
        self.modify('production.json',lambda d:d['scenes'][0]['instances'][0].update(asset='missing'))
        with self.assertRaisesRegex(SpecError,'unknown asset'):load_v2(self.path)
    def test_duplicate_shot(self):
        self.modify('production.json',lambda d:d['shots'].append(d['shots'][0]))
        with self.assertRaisesRegex(SpecError,'duplicate id'):load_v2(self.path)
    def test_cycle(self):
        self.modify('assets.json',lambda d:d['assets'][0]['parts'][0].update(parent='body'))
        with self.assertRaisesRegex(SpecError,'cyclic parent'):load_v2(self.path)
    def test_out_of_range(self):
        self.modify('production.json',lambda d:d['shots'][0]['camera']['keys'][1].update(frame=99))
        with self.assertRaisesRegex(SpecError,'within shot'):load_v2(self.path)
    def test_unknown_field(self):
        self.modify('production.json',lambda d:d.update(typo=True))
        with self.assertRaisesRegex(SpecError,'unknown fields'):load_v2(self.path)
    def test_escape(self):
        self.modify('production.json',lambda d:d.update(asset_catalog='../assets.json'))
        with self.assertRaisesRegex(SpecError,'escapes project'):load_v2(self.path)
