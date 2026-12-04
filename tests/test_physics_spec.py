import json
import shutil
import tempfile
import unittest
from pathlib import Path
from studio.spec import load_v2, SpecError

class PhysicsSpecTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project=Path(self.temp.name)/"project"
        shutil.copytree("benchmarks/physics-pendulum",self.project)
        self.path=self.project/"production.json"
        self.doc=json.loads(self.path.read_text())
        self.physics=self.doc["scenes"][0]["physics"]
        self.joint=self.physics["constraints"][0]
    def validate(self):
        self.path.write_text(json.dumps(self.doc))
        return load_v2(self.path)
    def test_valid_hinge(self):
        self.validate()
    def test_invalid_endpoint(self):
        self.joint["body_b"]="missing"
        with self.assertRaises(SpecError):self.validate()
    def test_reversed_limits(self):
        self.joint["hinge_limits_deg"]=[20,-20]
        with self.assertRaises(SpecError):self.validate()
    def test_wrong_limit_type(self):
        self.joint["slider_limits_m"]=[0,1]
        with self.assertRaises(SpecError):self.validate()
    def test_spring_requires_axes(self):
        self.joint["type"]="GENERIC_SPRING"
        del self.joint["hinge_limits_deg"]
        with self.assertRaises(SpecError):self.validate()
