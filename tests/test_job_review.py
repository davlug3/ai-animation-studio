import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode
from studio.job_api import resolve_review_artifact
from studio.job_store import JobStore
from studio.production_contracts import Production, Mode, Task, Executor
from studio.artifact_integrity import artifact

class ReviewTests(unittest.TestCase):
    def test_review_requires_registered_unchanged_passive_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            store=JobStore(root/"production-jobs.sqlite")
            job=store.enqueue(Production("p","r",Mode.NATIVE,(Task("render",Executor.BLENDER),)))["render"]
            attempt=store.claim("blender")["attempt"]
            output=root/"production-attempts"/job/attempt
            output.mkdir(parents=True)
            media=output/"frame.png"
            media.write_bytes(b"fixture")
            def url(path):
                return "/api/production/jobs/artifact?"+urlencode({"id":job,"path":path})
            with self.assertRaises(ValueError):
                resolve_review_artifact(url("frame.png"),root)
            store.finish(job,attempt,True,result={"output":f"{job}/{attempt}","manifest":[artifact(output,"frame.png")]})
            self.assertEqual(resolve_review_artifact(url("frame.png"),root),media)
            for path in ("../frame.png","unknown.png","review.html"):
                with self.assertRaises(ValueError):
                    resolve_review_artifact(url(path),root)
            media.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                resolve_review_artifact(url("frame.png"),root)
