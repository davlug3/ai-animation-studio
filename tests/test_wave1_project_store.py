import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from studio.project_store import ProjectStore
from studio.artifact_integrity import artifact, verify, fingerprint


class ProjectStoreTests(unittest.TestCase):
    def test_immutable_revisions_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "projects.sqlite"
            store = ProjectStore(path)
            first = store.create("p", "native", {"title": "first"})
            second = store.save("p", first, {"title": "second"})
            with self.assertRaises(ValueError):
                store.save("p", first, {"title": "conflict"})
            reopened = ProjectStore(path)
            self.assertEqual(reopened.get("p", first)["revision"]["document"]["title"], "first")
            self.assertEqual(reopened.get("p")["revision"]["id"], second)
            self.assertEqual(reopened.get("p")["revision"]["parent"], first)
            self.assertEqual(reopened.list_projects()[0]["head"], second)

    def test_concurrent_head_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = ProjectStore(Path(tmp) / "projects.sqlite")
            first = store.create("p", "native", {})
            def save(n):
                try:
                    return store.save("p", first, {"n": n})
                except ValueError:
                    return None
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(save, range(4)))
            self.assertEqual(sum(value is not None for value in results), 1)

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "asset.bin").write_bytes(b"test")
            manifest = [artifact(root, "asset.bin")]
            self.assertTrue(verify(root, manifest))
            with self.assertRaises(ValueError):
                verify(root, manifest * 2)
            (root / "asset.bin").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify(root, manifest)
            for path in ("../escape", "/etc/passwd", "C:\\secret", ""):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    artifact(root, path)
            self.assertNotEqual(fingerprint({}, {"version": 1}, {}),
                                fingerprint({}, {"version": 2}, {}))

    def test_access_time_change_is_not_content_change(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "asset.bin"
            path.write_bytes(b"test")
            # Force access time older than modification time on relatime mounts.
            os.utime(path, ns=(1, path.stat().st_mtime_ns))
            record = artifact(root, "asset.bin")
            self.assertEqual(record["bytes"], 4)
            self.assertTrue(verify(root, [record]))
