"""Regression coverage for environment specs and animated review artifacts."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from studio.director import inspect_plan
from studio.spec import schema_check, SpecError
from studio.production_review import publish_review
from studio.video_preview import encode_preview


class EnvironmentReviewTests(unittest.TestCase):
    def test_benchmarks(self):
        for name in ("outdoor-ph","engineering-coupling"):
            with self.subTest(name=name):
                plan=inspect_plan(Path("benchmarks")/name)
                self.assertEqual(len(plan["shots"]),2)

    def test_environment_schema(self):
        spec=json.loads(Path("benchmarks/outdoor-ph/production.json").read_text())
        schema_check(spec,"production")
        spec["scenes"][0]["mist"]["density"]=-1
        with self.assertRaises(SpecError):
            schema_check(spec,"production")

    def test_annotation_schema(self):
        spec=json.loads(Path("benchmarks/engineering-coupling/production.json").read_text())
        schema_check(spec,"production")
        spec["shots"][0]["annotations"][0]["size_m"]=0
        with self.assertRaises(SpecError):
            schema_check(spec,"production")

    def test_review_video(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            (root/"shot").mkdir()
            files=["shot/scene.blend","shot/000001.png","shot/000002.png","shot/preview.mp4"]
            for name in files:(root/name).write_bytes(b"fixture")
            plan=dict(status="ready_for_review",brief=dict(prompt="Demo"),shots=[dict(id="shot",frames=2)],artifacts=[dict(path=name,bytes=7) for name in files])
            page=root/publish_review(root,plan)
            self.assertIn('<video controls loop',page.read_text())
            self.assertIn('../shot/preview.mp4',page.read_text())
            self.assertEqual(json.loads((root/"review/review.json").read_text())["shots"][0]["video"],"shot/preview.mp4")
            (root/"shot/preview.mp4").unlink()
            with self.assertRaises(ValueError):publish_review(root,plan)

    @patch("studio.video_preview.subprocess.check_output")
    @patch("studio.video_preview.subprocess.run")
    def test_video_frame_count(self,run,probe):
        run.side_effect=lambda args,**kw:Path(args[-1]).write_bytes(b"encoded")
        probe.return_value=json.dumps(dict(streams=[dict(nb_read_frames="23",codec_name="h264",pix_fmt="yuv420p")]))
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):encode_preview(root,24,24,"ffmpeg")
            self.assertFalse((Path(root)/"preview.partial.mp4").exists())
            self.assertFalse((Path(root)/"preview.mp4").exists())
            probe.return_value=json.dumps(dict(streams=[dict(nb_read_frames="24",codec_name="h264",pix_fmt="yuv420p")]))
            self.assertEqual(encode_preview(root,24,24,"ffmpeg"),Path(root).resolve()/"preview.mp4")
