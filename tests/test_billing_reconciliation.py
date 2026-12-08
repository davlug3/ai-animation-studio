import tempfile
import unittest
import sqlite3
from pathlib import Path
from studio.cost_ledger import CostLedger

class BillingTests(unittest.TestCase):
    def test_settlement_and_remote_operation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cost.sqlite"
            ledger = CostLedger(path)
            ledger.authorize_scope("p",100)
            ledger.reserve("p","a",60)
            ledger.record_operation("a","fake","operation-1")
            ledger.reconcile("a",20,"invoice-1")
            self.assertEqual(ledger.summary("p")["remaining_microusd"],80)
            self.assertEqual(CostLedger(path).audit("p")[0]["actual"],20)
            with self.assertRaises(sqlite3.IntegrityError):
                ledger.reconcile("a",0,"duplicate")
            ledger.reserve("p","b",80)
            ledger.reconcile("b",90,"invoice-2")
            self.assertEqual(ledger.summary("p")["remaining_microusd"],-10)
            with self.assertRaises(ValueError):
                ledger.reserve("p","c",0)
