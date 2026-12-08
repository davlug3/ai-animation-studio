import tempfile
import unittest
from pathlib import Path
from studio.native_cache import NativeCache
from studio.artifact_integrity import artifact

class NativeCacheTests(unittest.TestCase):
    def test_restore_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "frame.png").write_bytes(b"fixture")
            cache = NativeCache(root / "cache", "runtime-v1")
            key = cache.key({"source":"hash"})
            manifest = [artifact(source, "frame.png")]
            cache.publish(key, source, manifest)
            self.assertEqual(cache.restore(key, root / "restored"), manifest)
            (root / "restored/frame.png").write_bytes(b"changed")
            self.assertEqual(cache.restore(key, root / "second"), manifest)
            self.assertNotEqual(key, NativeCache(root / "cache", "runtime-v2").key({"source":"hash"}))
            (root / "cache" / key / "media/frame.png").write_bytes(b"corrupt")
            self.assertIsNone(cache.restore(key, root / "miss"))
