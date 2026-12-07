import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio.pipeline import classify_prompt, plan_project, build_from_project, evaluate_gates, approve_project, critique_project, improve_project, improve_rendered_project, export_project, import_project
from studio.tts import synthesize, TTSError


class PipelineTests(unittest.TestCase):
    def test_classification_is_deterministic(self):
        result = classify_prompt("A scientific report about physics data")
        self.assertEqual(result["type"], "scientific")
        self.assertTrue(result["rationale"])

    def test_plan_project_has_all_stages(self):
        project = plan_project("Explain why the sky is blue. Use a clear hook. End with a CTA.", max_seconds=6)
        for key in ("classification", "research", "structure", "script", "storyboard", "shotlist", "audio_plan", "rights", "qa"):
            self.assertIn(key, project)
        self.assertEqual(len(project["storyboard"]), 5)
        self.assertEqual(len(project["shotlist"]), 5)
        self.assertFalse(project["qa"]["ready_to_publish"])

    def test_factful_research_is_blocked(self):
        project = plan_project("A news report about a new study", max_seconds=6)
        self.assertEqual(project["research"]["status"], "blocked")
        self.assertFalse(project["qa"]["gates"]["research"])

    def test_build_from_project_uses_script(self):
        project = plan_project("Hook. Point one. Point two. Point three. Follow now.", max_seconds=6)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            with patch("studio.pipeline.reel.build_reel", return_value={"qa": {"status": "ok"}}) as build:
                build_from_project(project, out, profile="draft")
            self.assertTrue(build.call_args.kwargs["script"] is project["script"])
            self.assertTrue(build.call_args.kwargs["shotlist"] is project["shotlist"])
            self.assertTrue(build.call_args.kwargs["storyboard"] is project["storyboard"])
            self.assertTrue((out / "project.json").is_file())

    def test_approve_project_updates_gates(self):
        project = plan_project("A news report about a study", max_seconds=6)
        project["research"]["claims"] = [{"id": "claim-1", "text": "A sourced claim.", "kind": "cited", "source": "https://example.com", "approved": False}]
        approve_project(project, research=True, rights=True, visual=True)
        self.assertTrue(project["qa"]["gates"]["research"])
        self.assertTrue(project["qa"]["gates"]["rights"])
        self.assertTrue(project["qa"]["gates"]["visual"])
        self.assertTrue(project["qa"]["ready_to_publish"])

    def test_approve_project_does_not_approve_unsourced_claims(self):
        project = plan_project("A news report about a study", max_seconds=6)
        approve_project(project, research=True)
        self.assertFalse(project["qa"]["gates"]["research"])

    def test_critique_reports_issues(self):
        project = plan_project("A news report about a study", max_seconds=6)
        report = critique_project(project)
        self.assertTrue(any("gate failed" in issue for issue in report["issues"]))

    def test_audio_plan_includes_full_cue_sheet(self):
        project = plan_project("A short explainer", max_seconds=6)
        kinds = {t["kind"] for t in project["audio_plan"]["tracks"]}
        self.assertIn("voiceover", kinds)
        self.assertIn("music", kinds)
        self.assertIn("ambience", kinds)
        self.assertIn("foley", kinds)

    def test_improve_project_is_bounded(self):
        project = plan_project("A news report about a study", max_seconds=6)
        improve_project(project, max_iterations=2)
        self.assertEqual(len(project["qa"]["improve_history"]), 2)

    def test_improve_rendered_project_safe_area_revision(self):
        project = plan_project("Stop wasting time. Use a clear hook. Show one point. End with a CTA. Follow now.", max_seconds=6)
        for beat in project["script"]["beats"]:
            if beat["id"] == "p3":
                beat["on_screen"] = "End with a CTA"
        calls = []
        def fake_build(current, out, **kwargs):
            calls.append(copy.deepcopy(current))
            out = Path(out); out.mkdir(parents=True)
            rendered = copy.deepcopy(current)
            rendered["qa"]["visual_approval"] = "pending"
            rendered["qa"]["safe_area"] = {"safe_area": {}, "shots": [], "violations": [] if len(calls) > 1 else [{"shot": "beat_p3", "object": "t_p3", "issue": "outside horizontal safe area", "bounds": [0.05, 0.95]}]}
            rendered["qa"].update(evaluate_gates(rendered))
            (out / "project.json").write_text(json.dumps(rendered))
            (out / "qa_report.json").write_text(json.dumps({"status": "ok", "audio": "present", "has_captions": True, "text_warnings": [], "safe_area": rendered["qa"]["safe_area"]}))
            return {"qa": {}}
        import copy
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline_dir = root / "baseline"; baseline_dir.mkdir()
            baseline = copy.deepcopy(project); baseline_path = baseline_dir / "project.json"; baseline_path.write_text(json.dumps(baseline))
            (baseline_dir / "qa_report.json").write_text(json.dumps({"status": "ok", "safe_area": {"violations": []}}))
            dest = root / "improved"
            with patch("studio.pipeline.build_from_project", side_effect=fake_build):
                result = improve_rendered_project(baseline_path, dest, max_iterations=3, probe=False)
            self.assertEqual(len(calls), 2)
            p3_calls = [[b for b in c["script"]["beats"] if b["id"] == "p3"][0]["on_screen"] for c in calls]
            self.assertEqual(p3_calls[0], "End with a CTA")
            self.assertEqual(p3_calls[1], "Use a CTA")
            self.assertTrue(Path(result["review"]).is_file())
            self.assertTrue((dest / "review.json").is_file())

    def test_improve_rendered_project_is_bounded_and_preserves_baseline(self):
        project = plan_project("Stop wasting time. Use a clear hook. Show one point. End with a CTA. Follow now.", max_seconds=6)
        for beat in project["script"]["beats"]:
            if beat["id"] == "p3":
                beat["on_screen"] = "End with a CTA"
        import copy
        calls = []
        def always_violation(current, out, **kwargs):
            calls.append(copy.deepcopy(current)); out=Path(out); out.mkdir(parents=True)
            rendered=copy.deepcopy(current); rendered["qa"]["safe_area"]={"violations":[{"shot":"beat_p3","object":"t_p3","issue":"outside horizontal safe area","bounds":[.05,.95]}]}
            (out/"project.json").write_text(json.dumps(rendered))
            (out/"qa_report.json").write_text(json.dumps({"status":"ok","audio":"present","has_captions":True,"text_warnings":[],"safe_area":rendered["qa"]["safe_area"]}))
            return {"qa":{}}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); src=root/"source"; src.mkdir(); p=src/"project.json"; original=json.dumps(project); p.write_text(original)
            dest=root/"out"
            with patch("studio.pipeline.build_from_project",side_effect=always_violation):
                result=improve_rendered_project(p,dest,max_iterations=2,probe=False)
            self.assertEqual(len(calls),2)
            self.assertEqual(len(result["history"]),2)
            self.assertEqual(p.read_text(),original)

    def test_export_import_roundtrip(self):
        project = plan_project("A short explainer", max_seconds=6)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bundle"
            export_project(project, dest)
            restored = import_project(dest)
            self.assertEqual(restored["prompt"], project["prompt"])

    def test_video_provider_records_manual_provenance(self):
        project = plan_project("A short explainer", max_seconds=6)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            with patch("studio.pipeline.reel.build_reel", return_value={"qa": {"status": "ok"}}):
                build_from_project(project, out, profile="draft", video_provider="runway")
            self.assertEqual(project["external_video"]["provider"], "runway")
            self.assertEqual(project["external_video"]["mode"], "manual")

    def test_tts_command_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "voice.wav"
            synthesize("command", "hello", dest, command="dd if=/dev/zero of={output} bs=1 count=1")
            self.assertTrue(dest.is_file())

    def test_tts_rejects_unknown_provider(self):
        with self.assertRaises(TTSError):
            synthesize("unknown", "hello", Path("/tmp/opencode/unused.wav"))


if __name__ == "__main__":
    unittest.main()