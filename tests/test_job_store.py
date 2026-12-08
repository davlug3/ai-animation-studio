import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from studio.job_store import JobStore
from studio.production_contracts import Executor, Mode, Production, Task


class JobStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "jobs.sqlite"
        self.store = JobStore(self.path)
        self.production = Production("p", "r", Mode.NATIVE, (
            Task("render", Executor.BLENDER),
            Task("edit", Executor.SHARED, ("render",)),
        ))
        self.ids = self.store.enqueue(self.production)

    def test_dependencies_and_restart(self):
        self.assertIsNone(self.store.claim("shared"))
        job = self.store.claim("blender")
        reopened = JobStore(self.path)
        self.assertEqual(reopened.get(job["id"])["state"], "running")
        self.assertFalse(reopened.finish(job["id"], "stale", True))
        self.assertTrue(reopened.finish(job["id"], job["attempt"], True))
        self.assertEqual(reopened.claim("shared")["id"], self.ids["edit"])
        self.assertEqual([e["state"] for e in reopened.events()],
                         ["queued", "queued", "running", "complete", "running"])

    def test_duplicate_enqueue_rolls_back(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.enqueue(self.production)
        self.assertEqual(len(self.store.events()), 2)

    def test_concurrent_claim(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.store.claim("blender"), range(4)))
        self.assertEqual(sum(result is not None for result in results), 1)

    def test_expiry_fails_closed(self):
        with patch("studio.job_store.time.time", return_value=100):
            job = self.store.claim("blender", 10)
        with patch("studio.job_store.time.time", return_value=111):
            self.assertFalse(self.store.heartbeat(job["id"], job["attempt"]))
            self.assertFalse(self.store.finish(job["id"], job["attempt"], True))
            self.assertEqual(self.store.recover_expired(), 1)
            self.assertEqual(self.store.get(job["id"])["state"], "failed")
            self.assertIsNone(self.store.claim("blender"))
            self.assertIsNone(self.store.claim("shared"))

    def test_cancel_wins(self):
        job = self.store.claim("blender")
        self.assertTrue(self.store.cancel(job["id"]))
        self.assertTrue(self.store.finish(job["id"], job["attempt"], True))
        self.assertEqual(self.store.get(job["id"])["state"], "canceled")
        self.assertTrue(self.store.cancel(self.ids["edit"]))
        self.assertIsNone(self.store.claim("shared"))
