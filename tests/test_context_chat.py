import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio.chat import apply_chat_proposal, propose_change
from studio.context import append_decision, sync_context
from studio.pipeline import plan_project, write_project
from studio.reel import compile_reel


class ContextChatTests(unittest.TestCase):
    def test_project_context_files_and_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); p = root / "project.json"
            project = plan_project("A short explainer", max_seconds=6)
            write_project(project, p)
            ctx = sync_context(p, project)
            self.assertTrue((root / "context" / "brief.md").is_file())
            self.assertTrue((root / "context" / "decisions.jsonl").is_file())
            self.assertTrue((root / "context" / "summary.md").is_file())
            append_decision(p, "Keep concise style", approved=True, reason="user preference")
            saved = json.loads(p.read_text())
            self.assertEqual(saved["context"]["approved_decisions"][0]["note"], "Keep concise style")

    def test_chat_proposes_diff_without_applying(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "project.json"
            project = plan_project("Stop wasting time. Use a clear hook. Show one point. End with a CTA. Follow now.", max_seconds=6)
            write_project(project, p)
            before = p.read_text()
            result = propose_change(p, "Make p3 shorter")
            self.assertFalse(result["approved"])
            self.assertTrue(result["diff"])
            self.assertEqual(p.read_text(), before)
            proposal = Path(tmp) / "proposal.json"; proposal.write_text(json.dumps(result))
            with self.assertRaises(ValueError):
                apply_chat_proposal(p, proposal, approve=False)
            revised = apply_chat_proposal(p, proposal, approve=True)
            p3 = [b for b in revised["script"]["beats"] if b["id"] == "p3"][0]
            self.assertEqual(p3["on_screen"], "Use a CTA")


class StylePackTests(unittest.TestCase):
    def test_style_pack_changes_palette_and_camera(self):
        script = plan_project("A short explainer", max_seconds=6)["script"]
        _, assets, production = compile_reel(script, "draft", style_pack={
            "palette": ["#000000", "#ff0000", "#00ff00", "#0000ff"],
            "camera": "locked 9:16 with slow push",
            "motion": "restrained",
            "type": "bold sans",
            "texture": "flat",
        })
        materials = {m["id"]: m for m in assets["materials"]}
        self.assertEqual(materials["accent"]["base_color"], [1.0, 0.0, 0.0])
        self.assertEqual(materials["accent2"]["base_color"], [0.0, 1.0, 0.0])
        self.assertEqual(materials["white"]["base_color"], [0.0, 0.0, 1.0])
        self.assertEqual(production["shots"][0]["camera"]["lens_mm"], 35)
        self.assertEqual(production["shots"][0]["camera"]["keys"][1]["location"][1], -3.02)


if __name__ == "__main__":
    unittest.main()