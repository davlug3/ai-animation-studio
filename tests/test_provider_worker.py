import tempfile
import unittest
from pathlib import Path
from threading import Event
from studio.provider_worker import ProviderWorker

class FakeProvider:
    timeout = 10
    calls = 0
    def generate_clip(self, prompt, output, settings):
        self.calls += 1
        output.write_bytes(b"fixture")
        return {"mode":"api", "source_url":"private"}

class ProviderWorkerTests(unittest.TestCase):
    def test_authorization_and_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            provider = FakeProvider()
            request = {"provider":"fake","approved":False,"prompt":"test",
                       "estimate_microusd":10,
                       "budget":{"max_seconds":10,"max_bytes":100,"min_free_bytes":0,"max_cost_microusd":10}}
            worker = ProviderWorker(lambda job: request, Path(tmp), {"fake":provider},
                                    probe=lambda path: {"status":"checked","has_video":True})
            job = {"id":"j","attempt":"a"}
            with self.assertRaises(ValueError):
                worker(job, Event())
            request["approved"] = True
            request["estimate_microusd"] = 11
            with self.assertRaises(ValueError):
                worker(job, Event())
            self.assertEqual(provider.calls, 0)
            request["estimate_microusd"] = 10
            result = worker(job, Event())
            self.assertEqual(result["approval"], "pending")
            self.assertNotIn("source_url", result)
            self.assertEqual(provider.calls, 1)
