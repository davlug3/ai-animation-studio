import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from studio.production_runtime import Runtime
from studio.artifact_integrity import artifact

class RuntimeTests(unittest.TestCase):
    def test_snapshot_and_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "production.json").write_text("{}")
            def inspect(path):
                item = artifact(path, "production.json")
                return {"inputs": {item["path"]: item["sha256"]}}
            def execute(source, output):
                output.mkdir()
                (output / "scene.blend").write_bytes(b"fixture")
                record = artifact(output, "scene.blend")
                return {"status":"ready_for_review", "render_checkpoint":[record], "artifacts":[record]}
            with patch("studio.production_runtime.inspect_plan", side_effect=inspect):
                runtime = Runtime(root / "output")
                revision = runtime.import_native("project", source)
                (source / "production.json").write_text('{"edited": true}')
                ids = runtime.submit_native("project", revision)
                self.assertEqual(runtime.run_native_once(execute)["state"], "complete")
                self.assertEqual(runtime.jobs.get(ids["render"])["state"], "complete")
                self.assertIsNone(runtime.run_native_once(execute))
                snapshot = runtime.resolve_native({"project":"project","revision":revision})
                self.assertEqual((snapshot / "production.json").read_text(), "{}")
                (snapshot / "production.json").write_text("corrupt")
                with self.assertRaises(ValueError):
                    runtime.resolve_native({"project":"project","revision":revision})

    def test_worker_device_configuration(self):
        from studio.engine_adapters import NativeAdapter
        from studio.native_cache import NativeCache
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                NativeAdapter(None, root, device="invalid")
            self.assertNotEqual(NativeCache(root, "same", "CPU").key({}),
                                NativeCache(root, "same", "CUDA").key({}))
            runtime = Runtime(root)
            with patch("studio.production_runtime.NativeAdapter") as adapter:
                runtime.run_native_once(blender="/opt/blender", device="CUDA")
                self.assertEqual(adapter.call_args.kwargs["device"], "CUDA")
                self.assertEqual(adapter.call_args.kwargs["blender"], "/opt/blender")
