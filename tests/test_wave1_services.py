import tempfile
import unittest
from pathlib import Path
from studio.job_store import JobStore
from studio.job_api import dispatch_get
from studio.job_worker import Worker
from studio.production_contracts import Production, Mode, Executor, Task
from studio.media_contracts import Asset, Clip, Track, Timeline

class ServiceTests(unittest.TestCase):
    def test_worker_and_api(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "jobs.sqlite"
            store = JobStore(path)
            ids = store.enqueue(Production("p", "r", Mode.NATIVE, (Task("a", Executor.SHARED),)))
            worker = Worker(store, {Executor.SHARED: lambda job, cancel: True})
            self.assertEqual(worker.run_once(Executor.SHARED)["state"], "complete")
            body, status = dispatch_get("/api/production/jobs/status?id=" + ids["a"], path)
            self.assertEqual(status, 200)
            self.assertNotIn("attempt", body["job"])
            body, status = dispatch_get("/api/production/jobs/events?after=0", path)
            self.assertEqual(status, 200)
            self.assertEqual(len(body["events"]), 3)
            self.assertEqual(dispatch_get("/api/production/jobs/events?limit=0", path)[1], 400)
            self.assertIsNone(dispatch_get("/api/jobs", path))

    def test_timeline(self):
        asset = Asset("a", "v1", "a"*64, "assets/a.mp4", "original", "owned")
        clip = Clip("c", "a", "v1", 0, 0, 24)
        self.assertEqual(Timeline(24000, 1001, (Track("v", "video", (clip,)),)).validate([asset]), 24)
        with self.assertRaises(ValueError):
            Timeline(24, 1, (Track("v", "video", (clip, Clip("d","a","v1",12,0,24))),)).validate([asset])
        with self.assertRaises(ValueError):
            Asset("a","v1","a"*64,"../a","original","owned").validate()
