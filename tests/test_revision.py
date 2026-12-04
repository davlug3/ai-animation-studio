import json
import tempfile
import unittest
from pathlib import Path
from studio.revision import revise
from studio.spec import load_v2

class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.project=Path("benchmarks/product-studio").resolve()
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest=Path(self.temp.name)/"revised"

    def test_targeted_revision(self):
        before=(self.project/"assets.json").read_bytes()
        revise(self.project,self.dest,{"reason":"Reduce cap roughness","edits":[{"kind":"material","id":"silver","changes":{"roughness":0.12}}]})
        _,cat=load_v2(self.dest/"production.json")
        self.assertEqual(next(m for m in cat["materials"] if m["id"]=="silver")["roughness"],0.12)
        self.assertEqual(before,(self.project/"assets.json").read_bytes())

    def test_unknown_target(self):
        with self.assertRaises(ValueError):
            revise(self.project,self.dest,{"reason":"Test","edits":[{"kind":"material","id":"missing","changes":{"roughness":0.12}}]})
        self.assertFalse(self.dest.exists())

    def test_invalid_value(self):
        with self.assertRaises(ValueError):
            revise(self.project,self.dest,{"reason":"Test","edits":[{"kind":"material","id":"silver","changes":{"roughness":2}}]})
        self.assertFalse(self.dest.exists())

    def test_id_change_rejected(self):
        with self.assertRaises(ValueError):
            revise(self.project,self.dest,{"reason":"Test","edits":[{"kind":"material","id":"silver","changes":{"id":"renamed"}}]})
