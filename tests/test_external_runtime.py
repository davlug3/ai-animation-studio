import tempfile
import unittest
from pathlib import Path
from studio.production_runtime import Runtime
from studio.cost_ledger import CostLedger

class Provider:
    timeout = 5
    def generate_clip(self, prompt, output, settings):
        output.write_bytes(b"fake media")
        return {"mode":"api"}

class ExternalRuntimeTests(unittest.TestCase):
    def test_authorized_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Runtime(Path(temp))
            rev = runtime.projects.create("p","assisted",{"kind":"external-request","prompt":"example"})
            CostLedger(Path(temp)/"production-costs.sqlite").authorize_scope("p",100)
            ids = runtime.submit_external("p",rev)
            def authorize(job, doc):
                return {"approved":True,"provider":"fake","prompt":doc["prompt"],
                        "estimate_microusd":20,"budget":{"max_seconds":5,"max_bytes":100,
                        "min_free_bytes":0,"max_cost_microusd":20}}
            result = runtime.run_external_once({"fake":Provider()},authorize,
                       probe=lambda path:{"status":"checked","has_video":True})
            self.assertEqual(result["id"],ids["generate"])
            self.assertEqual(result["state"],"complete")
            self.assertEqual(result["result"]["kind"],"external")
            self.assertEqual(CostLedger(Path(temp)/"production-costs.sqlite").summary("p")["reserved_microusd"],20)
