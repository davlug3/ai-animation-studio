import json
import tempfile
import unittest
from pathlib import Path

from studio import editor_server


class EditorServerJobsTest(unittest.TestCase):
    def test_reconcile_marks_running_and_queued_as_failed(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td)
            (runs / "a").mkdir()
            (runs / "a" / "status.json").write_text(json.dumps({"id": "a", "status": "running", "stage": "Render"}))
            (runs / "b").mkdir()
            (runs / "b" / "status.json").write_text(json.dumps({"id": "b", "status": "queued", "stage": "Queued"}))
            (runs / "c").mkdir()
            (runs / "c" / "status.json").write_text(json.dumps({"id": "c", "status": "complete", "stage": "Complete"}))
            recovered = editor_server.reconcile_runs(runs)
            self.assertEqual({r["id"] for r in recovered}, {"a", "b"})
            a = json.loads((runs / "a" / "status.json").read_text())
            b = json.loads((runs / "b" / "status.json").read_text())
            c = json.loads((runs / "c" / "status.json").read_text())
            self.assertEqual(a["status"], "failed")
            self.assertEqual(b["status"], "failed")
            self.assertIn("restart", a["error"].lower())
            self.assertTrue(a["finished_at"])
            self.assertEqual(c["status"], "complete")

    def test_reconcile_handles_corrupt_status(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td)
            (runs / "bad").mkdir()
            (runs / "bad" / "status.json").write_text("{not json")
            recovered = editor_server.reconcile_runs(runs)
            self.assertEqual(recovered[0]["status"], "corrupt")

    def test_cancel_requested_by_flag_or_status(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            (folder / "status.json").write_text(json.dumps({"status": "running"}))
            self.assertFalse(editor_server.cancel_requested(folder))
            (folder / "status.json").write_text(json.dumps({"status": "cancel_requested"}))
            self.assertTrue(editor_server.cancel_requested(folder))
            (folder / "status.json").write_text(json.dumps({"status": "running"}))
            (folder / "cancel.flag").write_text("cancelled\n")
            self.assertTrue(editor_server.cancel_requested(folder))


class PipelineWebTests(unittest.TestCase):
    def test_pipeline_document_and_projects(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);old=editor_server.OUTPUT;editor_server.OUTPUT=root;output=root/'reel';output.mkdir()
            (output/'project.json').write_text(json.dumps({'prompt':'x','qa':{'visual_approval':'pending'},'context':{}}))
            try:
                self.assertEqual(editor_server.pipeline_projects(),['reel'])
                doc=editor_server.pipeline_document('reel');self.assertEqual(doc['id'],'reel');self.assertEqual(doc['project']['prompt'],'x')
            finally:editor_server.OUTPUT=old


if __name__ == "__main__":
    unittest.main()
