"""Explicit input fingerprints and confined artifact integrity verification."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath


def fingerprint(inputs, runtime, settings):
    body = json.dumps({"version": 1, "inputs": inputs, "runtime": runtime,
                       "settings": settings}, sort_keys=True, separators=(",", ":"),
                      allow_nan=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def artifact(root, relative):
    root = Path(root).resolve()
    if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative:
        raise ValueError("Expected portable relative artifact path")
    rel = PurePosixPath(relative)
    if not rel.parts or rel.is_absolute() or ".." in rel.parts:
        raise ValueError("Expected confined relative artifact path")
    path = (root / Path(*rel.parts)).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Missing or unconfined artifact")
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        after = os.fstat(stream.fileno())
        # Windows fstat and path.stat can report different identity fields.
        # Reopen the path while the original handle is still live, comparing
        # equivalent handle metadata rather than weakening the identity check.
        with path.open("rb") as current:
            path_after = os.fstat(current.fileno())
    # Reading changes atime on some filesystems; it is not a content change.
    def signature(stat):
        return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    if signature(before) != signature(after) or signature(after) != signature(path_after) or not after.st_size:
        raise ValueError("Empty or changed artifact")
    return {"path": rel.as_posix(), "bytes": after.st_size, "sha256": digest}


def verify(root, manifest):
    if not isinstance(manifest, list) or not manifest:
        raise ValueError("Expected nonempty artifact manifest")
    seen = set()
    for item in manifest:
        if not isinstance(item, dict) or set(item) != {"path", "bytes", "sha256"}:
            raise ValueError("Invalid artifact record")
        actual = artifact(root, item["path"])
        if actual["path"] in seen or actual != item:
            raise ValueError("Duplicate artifact or integrity mismatch")
        seen.add(actual["path"])
    return True
