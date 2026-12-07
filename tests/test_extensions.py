import json
import tempfile
import unittest
from pathlib import Path

from studio.mockups import create_mockups
from studio.pipeline import plan_project, run_stage, write_project
from studio.provider_registry import load_provider_registry, save_provider_registry
from studio.providers import create_provider, ClaudeProvider, ChatGPTProvider


class MockupTests(unittest.TestCase):
    def test_create_per_shot_mockups(self):
        with tempfile.TemporaryDirectory() as tmp:
            project=plan_project("Stop wasting time. Use a clear hook. Show one point. End with a CTA. Follow now.",max_seconds=6)
            outputs=create_mockups(project,Path(tmp)/"mockups")
            self.assertEqual(len(outputs),5)
            for item in outputs:
                self.assertTrue(Path(item["path"]).is_file())
            self.assertTrue((Path(tmp)/"mockups"/"mockups.json").is_file())


class StageTests(unittest.TestCase):
    def test_independent_storyboard_and_shotlist_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"project.json";write_project(plan_project("A short explainer",max_seconds=6),p)
            run_stage(p,"storyboard")
            run_stage(p,"shotlist")
            project=json.loads(p.read_text());self.assertEqual(len(project["storyboard"]),5);self.assertEqual(len(project["shotlist"]),5)


class ProviderRegistryTests(unittest.TestCase):
    def test_secret_free_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"project.json";write_project(plan_project("A short explainer"),p)
            registry=load_provider_registry(p);registry["research"]["api_key"]="secret";registry["research"]["provider"]="ollama"
            saved=save_provider_registry(p,registry);text=saved.read_text();self.assertNotIn("secret",text);self.assertIn("ollama",text)

    def test_chatgpt_and_claude_adapters(self):
        self.assertIsInstance(create_provider("chatgpt","test-model"),ChatGPTProvider)
        self.assertIsInstance(create_provider("claude","test-model"),ClaudeProvider)


if __name__=='__main__':
    unittest.main()