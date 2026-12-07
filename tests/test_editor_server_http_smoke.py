import json
import tempfile
import threading
import urllib.request
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

from studio import editor_server


class EditorServerHttpSmokeTest(unittest.TestCase):
    def test_http_smoke_endpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "output"
            output.mkdir()
            registry = root / "studio" / "parameters"
            registry.mkdir(parents=True)
            review = root / "review"; review.mkdir()
            (review / "pipeline.html").write_text("<html><body>Pipeline</body></html>")
            (review / "pipeline.js").write_text("")
            workspace = root / "workspace"
            workspace.mkdir()
            benchmarks = root / "benchmarks"
            benchmarks.mkdir()
            old = (editor_server.ROOT, editor_server.OUTPUT, editor_server.RUNS, editor_server.REGISTRY)
            editor_server.ROOT = root
            editor_server.OUTPUT = output
            editor_server.RUNS = output / "runs"
            editor_server.RUNS.mkdir(parents=True, exist_ok=True)
            editor_server.REGISTRY = registry
            server = ThreadingHTTPServer(("127.0.0.1", 0), editor_server.Handler)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{port}"
                for path in ("/pipeline", "/tools/pipeline.js", "/api/modules", "/api/projects", "/api/jobs", "/api/library"):
                    with urllib.request.urlopen(base + path, timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        data = json.load(resp) if resp.headers.get_content_type() == "application/json" else None
                        if data is not None:
                            self.assertIsNotNone(data)
            finally:
                server.shutdown()
                server.server_close()
                editor_server.ROOT, editor_server.OUTPUT, editor_server.RUNS, editor_server.REGISTRY = old


if __name__ == "__main__":
    unittest.main()