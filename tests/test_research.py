import tempfile
import threading
import unittest
from pathlib import Path

from studio.research import verify_url


class ResearchTests(unittest.TestCase):
    def test_verify_url_local_server(self):
        import functools
        from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
        from threading import Thread
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("hello")
            handler = functools.partial(SimpleHTTPRequestHandler, directory=str(root))
            server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            port = server.server_address[1]
            try:
                result = verify_url(f"http://127.0.0.1:{port}/index.html")
                self.assertTrue(result["reachable"])
                self.assertEqual(result["status"], 200)
            finally:
                server.shutdown(); server.server_close()


if __name__ == "__main__":
    unittest.main()