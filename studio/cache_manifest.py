"""Verified cache entries; caller must supply complete runtime and input fingerprints."""
import json
import os
import re
import tempfile
from pathlib import Path
from .artifact_integrity import verify

class CacheManifest:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key):
        if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{64}", key):
            raise ValueError("Invalid cache fingerprint")
        return self.root / (key + ".json")

    def publish(self, key, output, manifest):
        verify(output, manifest)
        path = self._path(key)
        body = {"version": 1, "fingerprint": key, "manifest": manifest}
        with tempfile.NamedTemporaryFile(mode="w", dir=self.root, delete=False) as stream:
            temp = Path(stream.name)
            try:
                json.dump(body, stream, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                temp.unlink(missing_ok=True)
                raise
        try:
            # Never replace a previously published entry.
            os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)

    def lookup(self, key, output):
        try:
            body = json.loads(self._path(key).read_text())
            if body["version"] != 1 or body["fingerprint"] != key:
                return None
            verify(output, body["manifest"])
            return body["manifest"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
