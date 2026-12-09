import unittest
from unittest.mock import Mock,patch
from studio.quality_repair import propose,apply
class RepairTests(unittest.TestCase):
    def setUp(self):
        self.rt=Mock()
        self.rt.jobs.get.return_value={"project":"p","revision":"r"}
        self.spec={"shots":[{"id":"s","scene":"scene"},{"id":"other","scene":"scene"}],"scenes":[{"id":"scene","lights":[{"id":"key","power_w":100}]}]}
    def test_bounded_revision(self):
        with patch("studio.quality_repair.read_report",return_value={"issues":[{"code":"near_black_frame"}]}),patch("studio.quality_repair.document",return_value={"spec":self.spec}),patch("studio.quality_repair.revise",return_value="new") as save:
            p=propose(self.rt,"j","s")
            self.assertEqual(p["changes"][0]["after"],125)
            self.assertEqual(p["affected_shots"],["s","other"])
            self.assertEqual(apply(self.rt,"j","s",p["token"]),"new")
            self.assertEqual(self.spec["scenes"][0]["lights"][0]["power_w"],100)
            self.assertEqual(save.call_args.args[3]["scenes"][0]["lights"][0]["power_w"],125)
            with self.assertRaises(ValueError):apply(self.rt,"j","s","stale")
    def test_conflicting_exposure(self):
        with patch("studio.quality_repair.read_report",return_value={"issues":[{"code":"near_black_frame"},{"code":"high_exposure_candidate"}]}),patch("studio.quality_repair.document",return_value={"spec":self.spec}):
            self.assertEqual(propose(self.rt,"j","s")["changes"],[])
