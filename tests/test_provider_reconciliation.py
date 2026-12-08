import tempfile
import unittest
from pathlib import Path
from studio.cost_ledger import CostLedger
from studio.provider_reconciliation import cancel_recorded

class Fake:
    def cancel_operation(self, operation):
        self.operation=operation

class ReconciliationTests(unittest.TestCase):
    def test_cancel_does_not_release_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger=CostLedger(Path(tmp)/"cost.sqlite")
            ledger.authorize_scope("p",100)
            ledger.reserve("p","a",60)
            ledger.record_operation("a","fake","remote")
            with self.assertRaises(ValueError): cancel_recorded(ledger,"a",{})
            provider=Fake()
            result=cancel_recorded(ledger,"a",{"fake":provider})
            self.assertEqual(provider.operation,"remote")
            self.assertFalse(result["terminal_confirmed"])
            self.assertEqual(ledger.summary("p")["remaining_microusd"],40)
