"""Trusted native director and returned-artifact adapters."""
from pathlib import Path
from .artifact_integrity import verify, artifact
from .media_contracts import identifier

class NativeAdapter:
    def __init__(self, resolve_source, output_root, execute=None):
        self.resolve_source = resolve_source
        self.output_root = Path(output_root).resolve()
        if execute is None:
            from .director import execute
        self.execute = execute

    def __call__(self, job, cancel):
        if cancel.is_set():
            return False
        source = Path(self.resolve_source(job))
        output = self.output_root / identifier(job["id"]) / identifier(job["attempt"])
        if not output.resolve().is_relative_to(self.output_root):
            raise ValueError("Unconfined output")
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists():
            raise ValueError("Attempt output already exists")
        result = self.execute(source, output)
        if cancel.is_set() or result.get("status") != "ready_for_review":
            return False
        verify(output, result.get("render_checkpoint", []))
        for item in result.get("artifacts", []):
            artifact(output, item["path"])
        return not cancel.is_set()

class ExternalArtifactAdapter:
    """Validate returned artifacts; does not submit external provider requests."""
    def __init__(self, resolve_manifest):
        self.resolve_manifest = resolve_manifest

    def __call__(self, job, cancel):
        if cancel.is_set():
            return False
        root, manifest = self.resolve_manifest(job)
        return verify(root, manifest) and not cancel.is_set()
