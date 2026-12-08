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
