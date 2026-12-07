import json
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio.audio_sync import audio_sync_report
from studio.pipeline import plan_project, plan_script_llm, run_stage, write_project
from studio.reel import plan_script, rendered_script, write_srt


class AgentScriptPlanningTests(unittest.TestCase):
    def test_provider_can_invent_and_author_full_reel_from_idea_only(self):
        class InventingProvider:
            def __init__(self): self.requests = []
            def generate(self, request):
                self.requests.append(request)
                return {
                    "title": "One tiny moment",
                    "beats": [
                        {"on_screen": "Sleepless nights don’t erase your story", "vo": "Sleepless nights don’t erase your story.", "seconds": 3},
                        {"on_screen": "A tiny snack finds you", "vo": "A tiny snack, a soft voice, or warm light finds you.", "seconds": 3},
                        {"on_screen": "One parent breathes", "vo": "One parent breathes. Another holds on.", "seconds": 3},
                        {"on_screen": "Small moments help", "vo": "Small moments make a big day gentler.", "seconds": 3},
                        {"on_screen": "Save one moment", "vo": "Save one tiny moment tonight.", "seconds": 3},
                    ],
                }
        provider = InventingProvider()
        project = plan_project("A warm original reel for first-time parents; invent everything", max_seconds=25, provider=provider)
        self.assertEqual(project["script"]["_planner"], "provider")
        self.assertNotEqual(project["script"]["beats"][0]["on_screen"], "A warm original reel for first-time parents; invent everything")
        self.assertEqual(project["script"]["beats"][0]["on_screen"], "Sleepless nights don’t erase your story")
        self.assertEqual(project["script"]["beats"][1]["on_screen"], "A tiny snack finds you")
        self.assertEqual(project["script"]["total_seconds"], 15)
        script_request = next(request for request in provider.requests if request.get("task") == "faceless_explainer_script")
        self.assertIn("invent", script_request["prompt"].lower())
        self.assertEqual(project["script"]["_planner_provider"], "InventingProvider")

    def test_provider_failure_falls_back_with_recorded_provenance(self):
        class BrokenProvider:
            def generate(self, request): raise RuntimeError("secret provider failure details")
        project = plan_project("An original idea; invent if necessary", max_seconds=15, provider=BrokenProvider())
        self.assertEqual(project["script"]["_planner"], "heuristic-fallback")
        self.assertEqual(project["script"]["_planner_error"], "RuntimeError")
        self.assertNotIn("secret provider failure details", json.dumps(project))

    def test_shared_script_stage_uses_optional_provider(self):
        class Provider:
            def generate(self, request):
                return {"beats": [
                    {"on_screen": "One", "vo": "One", "seconds": 1},
                    {"on_screen": "Two", "vo": "Two", "seconds": 1},
                    {"on_screen": "Three", "vo": "Three", "seconds": 1},
                    {"on_screen": "Four", "vo": "Four", "seconds": 1},
                    {"on_screen": "Five", "vo": "Five", "seconds": 1},
                ]}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "project.json"
            write_project(plan_project("An original idea", max_seconds=15), p)
            run_stage(p, "script", provider=Provider(), max_seconds=15)
            saved = json.loads(p.read_text())
            self.assertEqual(saved["script"]["_planner"], "provider")
            self.assertEqual([b["on_screen"] for b in saved["script"]["beats"]], ["One", "Two", "Three", "Four", "Five"])

    def test_plan_script_llm_alias_is_available_from_pipeline(self):
        self.assertTrue(callable(plan_script_llm))


class RenderedTimingTests(unittest.TestCase):
    def test_shotlist_frames_drive_captions_audio_and_duration(self):
        script = plan_script("Hook. Point one. Point two. Point three. Follow.", max_seconds=15)
        original_seconds = [b["seconds"] for b in script["beats"]]
        shotlist = [
            {"frames": 24}, {"frames": 48}, {"frames": 24}, {"frames": 72}, {"frames": 48},
        ]
        rendered = rendered_script(script, shotlist=shotlist, fps=24)
        self.assertEqual([b["seconds"] for b in rendered["beats"]], [1, 2, 1, 3, 2])
        self.assertEqual(rendered["total_seconds"], 9)
        self.assertEqual(script["beats"][0]["seconds"], original_seconds[0], "source script must remain unchanged")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "captions.srt"
            write_srt(rendered, path)
            srt = path.read_text()
            self.assertIn("00:00:00,000 --> 00:00:01,000", srt)
            self.assertIn("00:00:01,000 --> 00:00:03,000", srt)
            self.assertIn("00:00:03,000 --> 00:00:04,000", srt)
            self.assertIn("00:00:04,000 --> 00:00:07,000", srt)
            self.assertIn("00:00:07,000 --> 00:00:09,000", srt)

    def test_write_srt_can_apply_shotlist_directly(self):
        script = plan_script("Hook. Point one. Point two. Point three. Follow.", max_seconds=15)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "captions.srt"
            write_srt(script, path, shotlist=[{"frames": 48}] * 5, fps=24)
            self.assertIn("00:00:00,000 --> 00:00:02,000", path.read_text())


class AudioSyncTests(unittest.TestCase):
    def test_timing_and_source_caption_checks_pass_for_aligned_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp); (out / "audio").mkdir()
            (out / "production.mp4").write_bytes(b"video")
            (out / "production.captioned.mp4").write_bytes(b"captioned")
            (out / "audio" / "mix.wav").write_bytes(b"audio")
            (out / "captions.srt").write_text("""1
00:00:00,000 --> 00:00:01,000
hello world

""")
            script = {"total_seconds": 1, "beats": [{"vo": "hello world", "seconds": 1}]}
            probes = {"video_duration": 1.0, "audio_duration": 1.0, "has_video": True, "has_audio": True}
            with patch("studio.audio_sync.probe_media", return_value=probes):
                result = audio_sync_report(out, script, rendered_duration=1.0, fps=24)
            self.assertEqual(result["timing_sync_gate"], "pass", result)
            self.assertTrue(result["captioned_master_present"])
            self.assertEqual(result["source_caption_match"], True)
            self.assertEqual(result["content_sync"]["status"], "not_checked_no_transcriber")

    def test_gaps_duration_mismatch_and_missing_captioned_master_fail_timing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp); (out / "audio").mkdir()
            (out / "production.mp4").write_bytes(b"video"); (out / "audio" / "mix.wav").write_bytes(b"audio")
            (out / "captions.srt").write_text("""1
00:00:00,500 --> 00:00:00,750
hello

2
00:00:01,000 --> 00:00:01,500
world

""")
            script = {"total_seconds": 1.5, "beats": [{"vo": "hello world", "seconds": 1.5}]}
            with patch("studio.audio_sync.probe_media", return_value={"video_duration": 1.5, "audio_duration": 1.5, "has_video": True, "has_audio": True}):
                result = audio_sync_report(out, script, rendered_duration=1.5, fps=24)
            self.assertEqual(result["timing_sync_gate"], "fail")
            self.assertFalse(result["captioned_master_present"])
            self.assertTrue(any("gap" in issue or "start" in issue for issue in result["issues"]))
            self.assertTrue(any("captioned" in issue for issue in result["issues"]))

    def test_optional_transcription_command_checks_lexical_content_not_just_timing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); out = root / "out"; out.mkdir(); (out / "audio").mkdir()
            (out / "production.mp4").write_bytes(b"video"); (out / "production.captioned.mp4").write_bytes(b"captioned"); (out / "audio" / "mix.wav").write_bytes(b"audio")
            (out / "captions.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nhello world\n\n")
            adapter = root / "transcribe.py"
            adapter.write_text("import pathlib,sys\npathlib.Path(sys.argv[2]).write_text('hello world')\n")
            command = " ".join(shlex.quote(part) for part in [sys.executable, str(adapter), "{input}", "{output}"])
            script = {"total_seconds": 1, "beats": [{"vo": "hello world", "seconds": 1}]}
            with patch("studio.audio_sync.probe_media", return_value={"video_duration": 1, "audio_duration": 1, "has_video": True, "has_audio": True}):
                result = audio_sync_report(out, script, rendered_duration=1, fps=24, transcription_command=command)
            self.assertEqual(result["content_sync"]["status"], "checked_lexical")
            self.assertEqual(result["content_sync"]["lexical_recall"], 1.0)
            self.assertEqual(result["content_sync_gate"], "pass")
            self.assertIn("phoneme", " ".join(result["limitations"]).lower())


if __name__ == "__main__":
    unittest.main()
