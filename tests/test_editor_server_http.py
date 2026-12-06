import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
import unittest


class EditorServerHttpTest(unittest.TestCase):
    def test_restart_reconciles_running_job(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # minimal fake repo layout: runs dir and status file
            runs = root / "output" / "runs" / "job123"
            runs.mkdir(parents=True)
            (runs / "status.json").write_text(json.dumps({"id": "job123", "module": "x", "status": "running", "stage": "Render", "started_at": time.time()}))
            # start server with cwd/root expecting real project layout is hard;
            # instead call reconcile_runs on this runs dir directly via subprocess using project module.
            cmd = [sys.executable, "-c", "from studio.editor_server import reconcile_runs; import json; print(json.dumps(reconcile_runs(r'%s')))" % (root / "output" / "runs")]
            r = subprocess.run(cmd, cwd=os.getcwd(), capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            status = json.loads((runs / "status.json").read_text())
            self.assertEqual(status["status"], "failed")
            self.assertIn("restart", status["error"].lower())


if __name__ == "__main__":
    unittest.main()
