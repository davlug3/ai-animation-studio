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

    def test_cloth_valid(self):
        self.assertTrue(load_v2(Path("benchmarks/physics-cloth/production.json")))

    def test_cloth_bad_pin(self):
        project=Path(self.temp.name)/"cloth"
        shutil.copytree("benchmarks/physics-cloth",project)
        path=project/"production.json"
        data=json.loads(path.read_text())
        data["scenes"][0]["physics"]["cloth"][0]["pin_vertices"]=[99999]
        path.write_text(json.dumps(data))
        with self.assertRaises(SpecError):load_v2(path)

    def wind_project(self):
        project=Path(self.temp.name)/"wind"
        shutil.copytree("benchmarks/physics-wind",project)
        path=project/"production.json"
        return path,json.loads(path.read_text())

    def test_wind_valid(self):
        self.assertTrue(load_v2(Path("benchmarks/physics-wind/production.json")))

    def test_duplicate_field(self):
        path,data=self.wind_project()
        fields=data["scenes"][0]["physics"]["fields"]
        fields.append(dict(fields[0]))
        path.write_text(json.dumps(data))
        with self.assertRaises(SpecError):load_v2(path)

    def test_invalid_field_type(self):
        path,data=self.wind_project()
        data["scenes"][0]["physics"]["fields"][0]["type"]="UNKNOWN"
        path.write_text(json.dumps(data))
        with self.assertRaises(SpecError):load_v2(path)

    def test_soft_body_valid(self):
        self.assertTrue(load_v2(Path("benchmarks/physics-soft-body/production.json")))

    def test_runtime_physics_revision(self):
        from studio.physics_runtime import snapshot
        source=Path("benchmarks/physics-soft-body")
        data=json.loads((source/"production.json").read_text())
        cfg=data["scenes"][0]["physics"]
        cfg["soft_bodies"][0]["step_min"]=40
        revision=snapshot(source,{"stage":cfg},Path(self.temp.name)/"revisions")
        saved=json.loads((revision/"production.json").read_text())
        self.assertEqual(saved["scenes"][0]["physics"]["soft_bodies"][0]["step_min"],40)
        self.assertNotEqual(saved,json.loads((source/"production.json").read_text()))
        cfg["soft_bodies"][0]["step_max"]=1
        with self.assertRaises(SpecError):snapshot(source,{"stage":cfg},Path(self.temp.name)/"revisions")
