import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio.pipeline import classify_prompt, plan_project, build_from_project, evaluate_gates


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
            self.assertTrue((out / "project.json").is_file())


if __name__ == "__main__":
    unittest.main()