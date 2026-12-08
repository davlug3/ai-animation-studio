import tempfile
import unittest
from pathlib import Path
from studio.production_runtime import Runtime
from studio.workspace_api import create_linked,import_project,queue_linked_native
from studio.workspace_parameters import fields
from studio.visual_review import record,history
from studio.artifact_integrity import artifact

class WorkspaceExtensionsTests(unittest.TestCase):
    def test_linked_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            runtime=Runtime(root)
            path=root/"assisted"/"session-a"/"session.json"
            path.parent.mkdir(parents=True)
            path.write_text("{}")
            revision=create_linked(runtime,"assisted-a","assisted","session-a")
            self.assertEqual(runtime.projects.get("assisted-a",revision)["revision"]["document"]["session"],"session-a")
            native=import_project(runtime,Path(__file__).resolve().parents[1],"native-a","d1-two-shot")
            revision=create_linked(runtime,"hybrid-a","hybrid","session-a","native-a")
            self.assertEqual(runtime.projects.get("hybrid-a",revision)["revision"]["document"]["native"]["revision"],native)
            jobs=queue_linked_native(runtime,"hybrid-a",revision)
            self.assertEqual(runtime.jobs.get(jobs["render"])["revision"],native)
            with self.assertRaises(ValueError): create_linked(runtime,"bad","assisted","missing")
    def test_review_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            runtime=Runtime(root)
            revision=import_project(runtime,Path(__file__).resolve().parents[1],"native-a","d1-two-shot")
            job=runtime.submit_native("native-a",revision)["render"]
            attempt=runtime.jobs.claim("blender")["attempt"]
            with self.assertRaises(ValueError): record(root,job,"approved","looks good")
            output=root/"production-attempts"/job/attempt
            output.mkdir(parents=True)
            (output/"frame.png").write_bytes(b"fixture")
            runtime.jobs.finish(job,attempt,True,result={"output":f"{job}/{attempt}","manifest":[artifact(output,"frame.png")]})
            record(root,job,"approved","looks good")
            record(root,job,"rejected","needs revision")
            self.assertEqual([r["decision"] for r in history(root,job)],["rejected","approved"])
            (output/"frame.png").write_bytes(b"changed")
            with self.assertRaises(ValueError): record(root,job,"approved","tampered")
    def test_parameters(self):
        self.assertEqual(len({tuple(f["path"]) for f in fields()}),len(fields()))
