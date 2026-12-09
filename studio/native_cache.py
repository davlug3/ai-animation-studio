"""Opt-in native cache: reuse verified media, never reuse approvals or run manifests."""
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from .artifact_integrity import artifact, fingerprint, verify

class NativeCache:
    def __init__(self, root, runtime_identity, device="CPU"):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        if not isinstance(runtime_identity, str) or not runtime_identity.strip():
            raise ValueError("Explicit trusted runtime identity required")
        self.runtime_identity = runtime_identity
        self.device = device

    def key(self, inputs):
        return fingerprint(inputs, {"identity":self.runtime_identity}, {"device":self.device,"cache_schema":1})

    def restore(self, key, output):
        entry = self.root / key
        if not entry.resolve().is_relative_to(self.root):
            return None
        try:
            data = json.loads((entry / "manifest.json").read_text())
            if data["key"] != key:
                return None
            manifest = data["artifacts"]
            verify(entry / "media", manifest)
        except (OSError, ValueError, KeyError, TypeError):
            return None
        output.mkdir(parents=True, exist_ok=False)
        try:
            for item in manifest:
                dest = output / item["path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(entry / "media" / item["path"], dest)
            verify(output, manifest)
            return manifest
        except BaseException:
            shutil.rmtree(output)
            raise

    def publish(self, key, output, manifest):
        verify(output, manifest)
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            stage = Path(tmp) / "entry"
            media = stage / "media"
            media.mkdir(parents=True)
            for item in manifest:
                dest = media / item["path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(output / item["path"], dest)
            verify(media, manifest)
            (stage / "manifest.json").write_text(json.dumps({"key":key,"artifacts":manifest}))
            try:
                stage.rename(self.root / key)
            except OSError:
                if not (self.root / key).is_dir():
                    raise
