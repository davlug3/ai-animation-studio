import json
import shutil
import tempfile
import unittest
from pathlib import Path
from studio.production_runtime import Runtime
from studio.workspace_api import import_project,document,revise,revisions,sources

class WorkspaceTests(unittest.TestCase):
    def test_revision_workflow(self):
        repository=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            runtime=Runtime(Path(tmp))
            self.assertIn("d1-two-shot",sources(repository))
            first=import_project(runtime,repository,"test","d1-two-shot")
            spec=document(runtime,"test",first)["spec"]
            spec["shots"][0]["camera"]["lens_mm"]=55
            second=revise(runtime,"test",first,spec)
            self.assertNotEqual(first,second)
            self.assertEqual(document(runtime,"test",first)["spec"]["shots"][0]["camera"]["lens_mm"],50)
            self.assertEqual(document(runtime,"test",second)["spec"]["shots"][0]["camera"]["lens_mm"],55)
            self.assertEqual(len(revisions(runtime,"test")),2)
            with self.assertRaises(ValueError): revise(runtime,"test",first,spec)
            with self.assertRaises(ValueError): import_project(runtime,repository,"other","../outside")

    def test_rig_clips_are_immutable_and_validated(self):
        repository=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"source"
            shutil.copytree(repository/"benchmarks"/"d1-two-shot",source)
            spec=json.loads((source/"production.json").read_text())
            path=source/spec["asset_catalog"]
            catalog=json.loads(path.read_text())
            asset=next(a for a in catalog["assets"] if a["kind"]=="procedural")
            asset["rig"]={"bones":[{"id":"root","head":[0,0,0],"tail":[0,0,1]}],"clips":[{"id":"pose","frames":2,"tracks":[{"bone":"root","keys":[{"frame":1,"rotation_deg":[0,0,0]}]}]}]}
            path.write_text(json.dumps(catalog))
            runtime=Runtime(root/"runtime")
            first=runtime.import_native("rigtest",source)
            before=document(runtime,"rigtest",first)
            clips=next(a["clips"] for a in before["editing_assets"] if a["id"]==asset["id"])
            clips[0]["tracks"][0]["keys"][0]["rotation_deg"]=[10,0,0]
            second=revise(runtime,"rigtest",first,before["spec"],{asset["id"]:clips})
            def rotation(revision):
                data=document(runtime,"rigtest",revision)
                return next(a["clips"] for a in data["editing_assets"] if a["id"]==asset["id"])[0]["tracks"][0]["keys"][0]["rotation_deg"]
            self.assertEqual(rotation(first),[0,0,0])
            self.assertEqual(rotation(second),[10,0,0])
            clips[0]["tracks"][0]["bone"]="missing"
            with self.assertRaises(ValueError):
                revise(runtime,"rigtest",second,before["spec"],{asset["id"]:clips})
            self.assertEqual(runtime.projects.get("rigtest")["project"]["head"],second)
            self.assertEqual(rotation(second),[10,0,0])
            with self.assertRaises(ValueError):
                revise(runtime,"rigtest",first,before["spec"],{})
