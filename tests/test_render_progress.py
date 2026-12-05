import json
import os
import tempfile
import unittest
from pathlib import Path
from studio.render_progress import progress

class RenderProgressTests(unittest.TestCase):
    def test_frames_and_partial_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); run=root/"director-example-run-01"; shot=run/"first";shot.mkdir(parents=True)
            (run/"run.json").write_text(json.dumps({"status":"render","shots":[{"id":"first","frames":4},{"id":"second","frames":2}]}))
            for n,t in [(1,100),(2,102)]:
                p=shot/f"{n:06d}.png";p.write_bytes(b"\x89PNG\r\n\x1a\n"+b"\x00\x00\x00\x00IEND\xaeB\x60\x82");os.utime(p,(t,t))
            (shot/"000003.png").write_bytes(b"unfinished")
            result=progress(root,104)
            self.assertEqual(result["completed_frames"],2)
            self.assertEqual(result["total_frames"],6)
            self.assertEqual(result["eta_seconds"],8)
            self.assertEqual(result["shot"],"first")
    def test_no_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:self.assertIsNone(progress(tmp))
