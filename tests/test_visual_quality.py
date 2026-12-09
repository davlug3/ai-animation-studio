import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from studio.visual_quality import inspect_frames, inspect_geometry, PIXELS

class VisualQualityTests(unittest.TestCase):
    def test_dark_duplicate_flicker(self):
        values=iter([0,0,255,0])
        with patch("studio.visual_quality.complete_png",return_value=True):
            r=inspect_frames(Path("."),4,decoder=lambda p:bytes([next(values)])*(PIXELS*3))
        codes={i["code"] for i in r["issues"]}
        self.assertTrue(r["passed"])
        self.assertTrue({"near_black_frame","duplicate_sample_candidate","high_exposure_candidate","exposure_flicker_candidate"}<=codes)
    def test_missing_frames(self):
        with tempfile.TemporaryDirectory() as d:
            r=inspect_frames(d,2)
        self.assertFalse(r["passed"])
        self.assertEqual(len(r["issues"]),2)
    def test_bounded_sampling(self):
        with patch("studio.visual_quality.complete_png",return_value=True):
            r=inspect_frames(".",200,max_samples=10,decoder=lambda p:bytes(PIXELS*3))
        self.assertEqual(r["sampled_frames"],10)
        self.assertFalse(any(i["code"]=="duplicate_sample_candidate" for i in r["issues"]))
    def test_camera_candidate(self):
        r=inspect_geometry({"temporal_samples":[{"frame":1,"objects":[{"id":"a","render_visible":True,"camera_bounds":{"min":[2,0,1],"max":[3,1,2]}}]}]})
        self.assertEqual(r[0]["code"],"outside_camera_candidate")
