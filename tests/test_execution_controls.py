import io
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from threading import Event
from concurrent.futures import ThreadPoolExecutor
from studio.cost_ledger import CostLedger
from studio.process_runner import run_bounded

class ControlsTests(unittest.TestCase):
    def test_ledger(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ledger.sqlite"
            ledger = CostLedger(path)
            ledger.authorize_scope("p", 100)
            def reserve(n):
                try:
                    ledger.reserve("p", str(n), 60)
                    return True
                except ValueError:
                    return False
            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(sum(pool.map(reserve, range(4))), 1)
            self.assertEqual(CostLedger(path).summary("p")["remaining_microusd"],40)
            with self.assertRaises(ValueError):
                ledger.reserve("p","extra",41)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_deadline(self):
        with tempfile.TemporaryFile() as log:
            with self.assertRaises(TimeoutError):
                run_bounded([sys.executable,"-c","import time; time.sleep(30)"], log, Event(), 1)
            canceled = Event()
            canceled.set()
            with self.assertRaises(RuntimeError):
                run_bounded([sys.executable,"-c","raise SystemExit(1)"], log, canceled, 5)
