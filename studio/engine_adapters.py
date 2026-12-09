"""Trusted native director and returned-artifact adapters."""
from pathlib import Path
import json
import os
import sys
from .process_runner import run_bounded
from .artifact_integrity import verify, artifact
from .media_contracts import identifier

class NativeAdapter:
    safe_diagnostics = True
    def __init__(self, resolve_source, output_root, execute=None, register_result=False, timeout=1800, cache=None, max_memory_bytes=None, max_file_bytes=None, aggregate_memory_bytes=None, aggregate_output_bytes=None, blender="blender", device="CPU"):
        if device not in ("CPU", "CUDA", "OPTIX"):
            raise ValueError("Unsupported native render device")
        self.blender, self.device = blender, device
        self.resolve_source = resolve_source
        self.output_root = Path(output_root).resolve()
        self.execute = execute
        self.timeout = timeout
        self.cache = cache
        self.max_memory_bytes = max_memory_bytes
        self.max_file_bytes = max_file_bytes
        self.aggregate_memory_bytes = aggregate_memory_bytes
        self.aggregate_output_bytes = aggregate_output_bytes
        self.register_result = register_result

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
        key = None
        if self.cache is not None:
            from .director import inspect_plan
            key = self.cache.key(inspect_plan(source)['inputs'])
            cached = self.cache.restore(key, output)
            if cached is not None:
                if self.aggregate_output_bytes is not None:
                    from .aggregate_limits import directory_bytes
                    if directory_bytes(output)>self.aggregate_output_bytes: raise ValueError('Cached output exceeds budget')
                return {'kind':'native','output':output.relative_to(self.output_root).as_posix(),
                        'manifest':cached,'approval':'pending','cache_hit':True} if not cancel.is_set() else False
        if self.execute is not None:
            result = self.execute(source, output)
        elif os.name == 'posix':
            from .blender_runtime import windows_interop
            with (output.parent / (output.name + '.log')).open('w') as log:
                run_bounded([sys.executable, '-m', 'studio.director', 'execute',
                             str(source), '--output', str(output), "--blender", self.blender, "--device", self.device], log, cancel, self.timeout, self.max_memory_bytes, self.max_file_bytes, self.aggregate_memory_bytes, output, self.aggregate_output_bytes, windows_child=windows_interop(self.blender))
            result = json.loads((output / 'run.json').read_text())
        else:
            raise RuntimeError('Bounded native execution requires POSIX; use legacy director on Windows')
        if cancel.is_set() or result.get("status") != "ready_for_review":
            return False
        verify(output, result.get("render_checkpoint", []))
        manifest = {item["path"]: item for item in result["render_checkpoint"]}
        for item in result.get("artifacts", []):
            record = artifact(output, item["path"])
            if record["path"] in manifest and manifest[record["path"]] != record:
                raise ValueError("Artifact changed after checkpoint")
            manifest[record["path"]] = record
        if cancel.is_set():
            return False
        if self.cache is not None and key is not None:
            self.cache.publish(key, output, list(manifest.values()))
        if self.register_result:
            return {"kind": "native", "output": output.relative_to(self.output_root).as_posix(),
                    "manifest": list(manifest.values()), "approval": "pending"}
        return True

class ExternalArtifactAdapter:
    """Validate returned artifacts; does not submit external provider requests."""
    def __init__(self, resolve_manifest):
        self.resolve_manifest = resolve_manifest

    def __call__(self, job, cancel):
        if cancel.is_set():
            return False
        root, manifest = self.resolve_manifest(job)
        return verify(root, manifest) and not cancel.is_set()
