import tempfile
import unittest
from pathlib import Path
from studio.job_store import JobStore
from studio.production_contracts import Production, Mode, Task, Executor
from studio.cache_manifest import CacheManifest
from studio.artifact_integrity import artifact

class ResultTests(unittest.TestCase):
    def test_result_and_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            store = JobStore(Path(temp) / "jobs.sqlite")
            job = store.enqueue(Production("p","r",Mode.NATIVE,(Task("a",Executor.SHARED),)))["a"]
            attempt = store.claim("shared")["attempt"]
            store.finish(job, attempt, False)
            with self.assertRaises(ValueError):
                store.retry(job)
            self.assertTrue(store.retry(job, reconciled=True))
            next_attempt = store.claim("shared")["attempt"]
            self.assertFalse(store.finish(job, attempt, True, result={"bad": True}))
            self.assertTrue(store.finish(job, next_attempt, True, result={"approval":"pending"}))
            self.assertEqual(store.get(job)["result"], {"approval":"pending"})

    def test_cache_integrity(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "x").write_bytes(b"a")
            manifest = [artifact(root,"x")]
            cache = CacheManifest(root / "cache")
            cache.publish("a"*64, root, manifest)
            self.assertEqual(cache.lookup("a"*64, root), manifest)
            (root / "x").write_bytes(b"b")
            self.assertIsNone(cache.lookup("a"*64, root))
