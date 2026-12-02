import json
import tempfile
import unittest
from pathlib import Path
from studio.parameter_spec import load_parameters

SPEC=Path(__file__).resolve().parents[1]/'studio/parameters/walking.json'

class ParameterTests(unittest.TestCase):
    def load(self,values):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'config.json'
            p.write_text(json.dumps(values))
            return load_parameters(SPEC,p)

    def test_defaults(self):
        self.assertEqual(load_parameters(SPEC)['leg_extension'],99.5)

    def test_override(self):
        values=self.load({'shoulder_width':65})
        self.assertEqual(values['shoulder_width'],65)
        self.assertEqual(values['leg_extension'],99.5)

    def test_reject_invalid(self):
        for v in ({'unknown':1},{'leg_extension':100},{'leg_extension':99.51},{'shoulder_width':True},{'shoulder_width':float('nan')},[]):
            with self.subTest(v=v),self.assertRaises(ValueError):
                self.load(v)
