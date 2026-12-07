import tempfile
import unittest
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import functools

from studio.research import verify_claim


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


if __name__=='__main__':
    unittest.main()