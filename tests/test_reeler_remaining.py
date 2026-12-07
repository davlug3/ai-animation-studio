import copy
import json
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio.editor_server import shot_grid
from studio.mockups import create_ai_mockups, create_mockups
from studio.package import package_project, verify_package
from studio.pipeline import plan_project
from studio.provider_registry import (
    load_provider_registry,
    save_provider_registry,
    video_provider_for_stage,
)
from studio.video_providers import GoogleVeoProvider, RunwayAPIProvider, create_video_provider


class PortablePackageTests(unittest.TestCase):
    def test_package_retains_editable_outputs_and_removes_private_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()
            project = plan_project("A short original explainer", max_seconds=6)
            project["api_key"] = "do-not-package"
            project["rights"]["third_party"] = [{"name": "Original", "license": "CC0"}]
            project["audio_plan"]["tracks"].append({
                "kind": "voiceover",
                "path": str(root / "audio" / "voiceover.wav"),
            })
            project_path = root / "project.json"
            project_path.write_text(json.dumps(project))
            for relative in (
                "render/beat_hook/scene.blend",
                "audio/voiceover.wav",
                "render/beat_hook/000001.png",
                "review/index.html",
                "mockups/shot.svg",
                "production.mp4",
                "production.captioned.mp4",
                "captions.srt",
                "qa_report.json",
                "audio_manifest.json",
            ):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"{}" if relative.endswith(".json") else b"test")
            (root / "mockups" / "mockups.json").write_text(json.dumps([{
                "path": str(root / "mockups" / "shot.svg"),
                "ai_path": str(root / "mockups" / "shot-ai.png"),
            }]))
            (root / "context").mkdir(exist_ok=True)
            (root / "context" / "providers.json").write_text(json.dumps({
                "research": {"api_key": "secret"},
            }))
            (root / "context" / "decisions.jsonl").write_text(json.dumps({
                "note": "Open " + str(root / "private.md"),
                "api_key": "do-not-package",
            }) + "\n")
            (root / "context" / "brief.md").write_text("Original source: " + str(root) + "\n")

            bundle = Path(tmp) / "portable"
            package_project(project_path, bundle)

            self.assertTrue((bundle / "render" / "beat_hook" / "scene.blend").is_file())
            self.assertFalse((bundle / "render" / "beat_hook" / "000001.png").exists())
            self.assertTrue((bundle / "audio" / "voiceover.wav").is_file())
            self.assertTrue((bundle / "production.captioned.mp4").is_file())
            self.assertTrue((bundle / "captions.srt").is_file())
            self.assertTrue((bundle / "qa_report.json").is_file())
            self.assertTrue((bundle / "mockups" / "shot.svg").is_file())
            self.assertFalse((bundle / "context" / "providers.json").exists())
            self.assertNotIn(str(root), (bundle / "context" / "brief.md").read_text())
            self.assertNotIn(str(root), (bundle / "context" / "decisions.jsonl").read_text())
            self.assertNotIn("do-not-package", (bundle / "context" / "decisions.jsonl").read_text())
            packaged_project = json.loads((bundle / "project.json").read_text())
            self.assertNotIn("api_key", packaged_project)
            self.assertNotIn(str(root), (bundle / "project.json").read_text())
            mockup_index = json.loads((bundle / "mockups" / "mockups.json").read_text())
            self.assertNotIn(str(root), json.dumps(mockup_index))
            self.assertTrue((bundle / "licenses" / "reeler-license.txt").is_file())
            self.assertTrue((bundle / "licenses" / "assets.json").is_file())
            self.assertTrue((bundle / "REPRODUCTION.md").is_file())
            reproduction = (bundle / "REPRODUCTION.md").read_text()
            self.assertIn("stage", reproduction)
            self.assertIn("--stage render", reproduction)
            self.assertIn("verify-package", reproduction)
            self.assertEqual(verify_package(bundle)["ok"], True)
            with self.assertRaises(FileExistsError):
                package_project(project_path, bundle)


class AIMockupTests(unittest.TestCase):
    def test_trusted_cli_receives_shot_specific_prompt_and_retains_svg_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = plan_project("A short original explainer", max_seconds=6)
            adapter = root / "fake_ai_mockup.py"
            adapter.write_text(
                "import pathlib,sys\n"
                "source=pathlib.Path(sys.argv[1])\n"
                "output=pathlib.Path(sys.argv[2])\n"
                "prompt=sys.argv[3]\n"
                "assert source.is_file(), source\n"
                "assert source.read_text().startswith('<svg'), source.read_text()[:40]\n"
                "(output.with_suffix('.prompt.txt')).write_text(prompt)\n"
                "output.write_bytes(b'\\x89PNG\\r\\n\\x1a\\n' + b'test')\n"
            )
            command = " ".join(shlex.quote(part) for part in [
                sys.executable, str(adapter), "{input}", "{output}", "{prompt}",
            ])
            outputs = create_ai_mockups(project, root / "mockups", command)
            self.assertEqual(len(outputs), len(project["script"]["beats"]))
            for output in outputs:
                source = Path(output["path"])
                enhanced = Path(output["ai_path"])
                self.assertTrue(source.is_file())
                self.assertTrue(source.read_text().startswith("<svg"))
                self.assertTrue(source.with_suffix(".source.svg").is_file())
                self.assertTrue(enhanced.is_file())
                self.assertTrue(output["ai_enhanced"])
                prompt_file = enhanced.with_suffix(".prompt.txt")
                self.assertTrue(prompt_file.is_file())
                prompt = prompt_file.read_text()
                self.assertIn(output["beat"], prompt)
                self.assertIn("storyboard", prompt.lower())
                self.assertIn("composition", prompt.lower())
            saved = json.loads((root / "mockups" / "mockups.json").read_text())
            self.assertTrue(all(item["ai_enhanced"] for item in saved))


class VideoProviderTests(unittest.TestCase):
    def test_runway_image_to_video_uses_documented_async_api_and_provenance(self):
        provider = RunwayAPIProvider(api_key="test-secret", model="gen4_turbo", poll_interval=0, timeout=1)
        calls = []
        downloads = []

        def request(method, path, payload=None):
            calls.append((method, path, payload))
            if method == "POST":
                return {"id": "task-123"}
            return {
                "id": "task-123",
                "status": "SUCCEEDED",
                "output": ["https://cdn.example.com/result.mp4"],
                "cost": {"credits": 12},
            }

        provider._request = request
        provider._download = lambda url, output: downloads.append((url, output)) or output.write_bytes(b"video")
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "shot.mp4"
            result = provider.generate_clip("A paper boat", output, {
                "image": "https://example.com/board.png",
                "duration": 5,
                "ratio": "720:1280",
            })
            self.assertTrue(output.is_file())
            self.assertEqual(calls[0][0], "POST")
            self.assertEqual(calls[0][1], "/v1/image_to_video")
            payload = calls[0][2]
            self.assertEqual(payload["model"], "gen4_turbo")
            self.assertEqual(payload["promptText"], "A paper boat")
            self.assertEqual(payload["promptImage"], "https://example.com/board.png")
            self.assertEqual(payload["ratio"], "720:1280")
            self.assertEqual(payload["duration"], 5)
            self.assertEqual(calls[1], ("GET", "/v1/tasks/task-123", None))
            self.assertEqual(downloads[0][0], "https://cdn.example.com/result.mp4")
            self.assertEqual(result["provider"], "runway")
            self.assertEqual(result["mode"], "api")
            self.assertEqual(result["task_id"], "task-123")
            self.assertEqual(result["source_url"], "https://cdn.example.com/result.mp4")
            self.assertEqual(result["output"], str(output))
            self.assertNotIn("test-secret", json.dumps(result))
            self.assertNotIn("test-secret", json.dumps(calls))
            self.assertEqual(result["cost"], {"credits": 12})

    def test_runway_request_headers_match_official_api(self):
        provider = RunwayAPIProvider(api_key="test-secret", base_url="https://api.dev.runwayml.com")
        captured = {}

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"ok":true}'

        def fake_urlopen(request, timeout):
            captured["request"] = request
            captured["timeout"] = timeout
            return Response()

        with patch("studio.video_providers.urllib.request.urlopen", side_effect=fake_urlopen):
            self.assertEqual(provider._request("POST", "/v1/image_to_video", {"x": 1}), {"ok": True})
        request = captured["request"]
        headers = {key.lower(): value for key, value in request.header_items()}
        self.assertEqual(request.full_url, "https://api.dev.runwayml.com/v1/image_to_video")
        self.assertEqual(request.method, "POST")
        self.assertEqual(headers["authorization"], "Bearer test-secret")
        self.assertEqual(headers["x-runway-version"], "2024-11-06")
        self.assertEqual(headers["content-type"], "application/json")
        self.assertEqual(json.loads(request.data.decode()), {"x": 1})

    def test_runway_requires_explicit_api_mode_or_key(self):
        with self.assertRaisesRegex(ValueError, "RUNWAYML_API_SECRET"):
            RunwayAPIProvider(api_key="").generate_clip("test", Path("/tmp/opencode/unused.mp4"))

    def test_google_veo_predict_long_running_and_output_download(self):
        provider = GoogleVeoProvider(api_key="google-secret", model="veo-test", poll_interval=0, timeout=1)
        calls = []
        downloads = []

        def request(method, url, payload=None):
            calls.append((method, url, payload))
            if method == "POST":
                return {"name": "operations/op-123"}
            return {
                "done": True,
                "response": {"generateVideoResponse": {"generatedSamples": [{
                    "video": {"uri": "https://generativelanguage.googleapis.com/download/video"},
                }]}},
            }

        provider._request = request
        provider._download = lambda url, output: downloads.append(url) or output.write_bytes(b"video")
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "veo.mp4"
            result = provider.generate_clip("A paper boat", output, {
                "aspectRatio": "9:16", "durationSeconds": "8", "resolution": "720p",
            })
            self.assertEqual(calls[0][0], "POST")
            self.assertTrue(calls[0][1].endswith("/models/veo-test:predictLongRunning"))
            self.assertEqual(calls[0][2]["instances"], [{"prompt": "A paper boat"}])
            self.assertEqual(calls[0][2]["parameters"], {
                "aspectRatio": "9:16", "durationSeconds": "8", "resolution": "720p",
            })
            self.assertEqual(calls[1][0], "GET")
            self.assertTrue(calls[1][1].endswith("/operations/op-123"))
            self.assertEqual(downloads, ["https://generativelanguage.googleapis.com/download/video"])
            self.assertEqual(result["provider"], "google-veo")
            self.assertEqual(result["mode"], "api")
            self.assertEqual(result["task_id"], "operations/op-123")
            self.assertNotIn("google-secret", json.dumps(result))
            self.assertTrue(output.is_file())

    def test_provider_factories_select_documented_adapters_and_preserve_flow_manual(self):
        self.assertIsInstance(create_video_provider("runway-api"), RunwayAPIProvider)
        self.assertIsInstance(create_video_provider("google-veo"), GoogleVeoProvider)
        self.assertIsInstance(create_video_provider("google-flow"), __import__("studio.video_providers", fromlist=["FlowProvider"]).FlowProvider)
        self.assertIsInstance(create_video_provider("runway"), __import__("studio.video_providers", fromlist=["RunwayProvider"]).RunwayProvider)

    def test_google_flow_stays_manual_and_is_not_google_veo(self):
        from studio.video_providers import FlowProvider
        with tempfile.TemporaryDirectory() as tmp:
            result = FlowProvider().generate_clip("test", Path(tmp) / "flow.mp4")
            self.assertTrue((Path(tmp) / "flow.provider.json").is_file())
        self.assertEqual(result["provider"], "google-flow")
        self.assertEqual(result["mode"], "manual")


class ProviderAndShotGridTests(unittest.TestCase):
    def test_video_and_mockup_provider_registry_wiring(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "project.json"; p.write_text(json.dumps(plan_project("A short explainer")))
            registry = load_provider_registry(p)
            registry["video"].update({"provider": "runway-api"})
            registry["mockups"].update({
                "provider": "command",
                "command": "trusted-mockup {input} {output} {prompt}",
            })
            save_provider_registry(p, registry)
            self.assertEqual(video_provider_for_stage(p, "video"), "runway-api")
            project = json.loads(p.read_text())
            from studio.pipeline import run_stage
            with patch("studio.pipeline.create_mockups", side_effect=AssertionError("plain mockups called")):
                # Provider configuration is inspected here; command execution itself is tested above.
                config = load_provider_registry(p)["mockups"]
                self.assertEqual(config["command"], "trusted-mockup {input} {output} {prompt}")
            self.assertIn("runway-api", registry_choices())
            self.assertIn("google-veo", registry_choices())

    def test_registered_command_mockups_run_through_shared_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); p = root / "project.json"
            p.write_text(json.dumps(plan_project("A short original explainer", max_seconds=6)))
            adapter = root / "adapter.py"
            adapter.write_text(
                "import pathlib,sys\n"
                "pathlib.Path(sys.argv[2]).write_bytes(b'\\x89PNG\\r\\n\\x1a\\n' + b'test')\n"
            )
            command = " ".join(shlex.quote(part) for part in [sys.executable, str(adapter), "{input}", "{output}", "{prompt}"])
            registry = load_provider_registry(p); registry["mockups"].update({"provider": "command", "command": command}); save_provider_registry(p, registry)
            from studio.pipeline import run_stage
            result = run_stage(p, "mockups")
            self.assertTrue(result["ai_enhanced"])
            self.assertTrue(all(item["ai_enhanced"] for item in result["outputs"]))
            saved = json.loads(p.read_text())
            self.assertTrue(all(item["ai_enhanced"] for item in saved["mockups"]))

    def test_render_shot_selects_only_requested_shot_and_preserves_source(self):
        from studio.pipeline import render_shot
        project = plan_project("Stop wasting time. Use a clear hook. Show one point. End with a CTA. Follow now.", max_seconds=6)
        original = copy.deepcopy(project)
        with tempfile.TemporaryDirectory() as tmp:
            with patch("studio.pipeline.reel.build_reel", return_value={"qa": {}}) as build:
                render_shot(project, "beat_p3", Path(tmp) / "shot", probe=False)
        kwargs = build.call_args.kwargs
        self.assertEqual([b["id"] for b in kwargs["script"]["beats"]], ["p3"])
        self.assertEqual(kwargs["shotlist"][0]["id"], "shot-sb-p3")
        self.assertEqual(kwargs["storyboard"][0]["beat"], "p3")
        self.assertEqual(project, original)

    def test_shot_grid_merges_storyboard_shotlist_mockups_and_rendered_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); project = plan_project("Stop wasting time. Use a clear hook. Show one point. End with a CTA. Follow now.", max_seconds=6)
            mockups = create_mockups(project, root / "mockups")
            first = mockups[0]; beat = first["beat"]
            rendered = root / "rendered" / "render" / f"beat_{beat}"
            rendered.mkdir(parents=True); (rendered / "000001.png").write_bytes(b"png")
            (rendered / "scene.blend").write_bytes(b"blend")
            shots = shot_grid(project, root, "demo")
            self.assertEqual(len(shots), len(project["script"]["beats"]))
            card = next(item for item in shots if item["beat"] == beat)
            self.assertEqual(card["stable_id"], f"shot-sb-{beat}")
            self.assertEqual(card["render_shot"], f"beat_{beat}")
            self.assertEqual(card["title"], project["script"]["beats"][0]["on_screen"] if beat == "hook" else card["title"])
            self.assertTrue(card["mockup"]["url"].startswith("/demo/mockups/"))
            self.assertTrue(card["rendered_frame"]["url"].endswith("/000001.png"))
            self.assertTrue(card["rendered_scene_url"].endswith("/scene.blend"))
            self.assertIn("camera", card)
            self.assertIn("seconds", card)
            self.assertIn("frames", card)
            self.assertIn("audio", card)
            self.assertIn("animation", card)
            empty = shot_grid(plan_project("A short explainer", max_seconds=6), root / "empty", "empty")
            self.assertTrue(all(item["mockup"] is None for item in empty))
            self.assertTrue(all(item["rendered_frame"] is None for item in empty))


def registry_choices():
    import studio.provider_registry as registry
    return registry.PROVIDERS


if __name__ == "__main__":
    unittest.main()
