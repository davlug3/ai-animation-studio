import tempfile
import unittest
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import functools

from studio.research import verify_claim, verify_claim_deep


class ClaimVerificationTests(unittest.TestCase):
    def test_claim_level_source_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'index.html').write_text('<html><body>Reeler uses Blender to render editable scenes.</body></html>')
            server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start();port=server.server_address[1]
            try:
                result=verify_claim("Reeler uses Blender to render editable scenes",f"http://127.0.0.1:{port}/index.html")
                self.assertTrue(result["supported"]);self.assertGreater(result["score"],0.5)
                missing=verify_claim("Maya creates cartoon fish",f"http://127.0.0.1:{port}/index.html")
                self.assertFalse(missing["supported"])
            finally:
                server.shutdown();server.server_close()

    def test_deep_check_reports_contradiction_and_recency(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'index.html').write_text('<p>Reeler uses Blender. Reeler is not Blender. 2020-01-01</p>')
            server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=str(root)));Thread(target=server.serve_forever,daemon=True).start();port=server.server_address[1]
            try:
                result=verify_claim_deep("Reeler uses Blender",f"http://127.0.0.1:{port}/index.html",max_age_days=365)
                self.assertIn("blender",result["possible_contradictions"]);self.assertEqual(result["recency"]["status"],"stale");self.assertTrue(result["expert_review_required"])
            finally: server.shutdown();server.server_close()


if __name__=='__main__':
    unittest.main()