import tempfile
import unittest
from pathlib import Path
from threading import Event
from studio.project_store import ProjectStore
from studio.job_store import JobStore
from studio.production_service import ProductionService
from studio.artifact_integrity import artifact
from studio.engine_adapters import NativeAdapter, ExternalArtifactAdapter

class IntegrationTests(unittest.TestCase):
    def test_submission(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            projects = ProjectStore(root / "projects.sqlite")
            jobs = JobStore(root / "jobs.sqlite")
            rev = projects.create("p", "native", {"title":"first"})
            service = ProductionService(projects, jobs)
            ids = service.submit("p", rev, [{"id":"render","executor":"blender"}])
            self.assertEqual(jobs.get(ids["render"])["revision"], rev)
            with self.assertRaises(ValueError):
                service.submit("p", rev, [{"id":"external","executor":"external"}])

    def test_native_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def execute(source, output):
                output.mkdir()
                (output / "scene.blend").write_bytes(b"fixture")
                item = artifact(output, "scene.blend")
                return {"status":"ready_for_review","render_checkpoint":[item],"artifacts":[item]}
            adapter = NativeAdapter(lambda job: root, root / "outputs", execute)
            job = {"id":"job","attempt":"attempt"}
            self.assertTrue(adapter(job, Event()))
            out = root / "outputs/job/attempt"
            manifest = [artifact(out, "scene.blend")]
            self.assertTrue(ExternalArtifactAdapter(lambda job: (out, manifest))(job, Event()))
            (out / "scene.blend").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                ExternalArtifactAdapter(lambda job: (out, manifest))(job, Event())
            with self.assertRaises(ValueError):
                adapter(job, Event())
