"""Opt-in provider adapter for trusted configuration; no automatic paid submissions."""
from pathlib import Path
from .artifact_integrity import artifact
from .artifact_service import _media_probe
from .execution_budget import ExecutionBudget
from .media_contracts import identifier

class ProviderWorker:
    def __init__(self, resolve_request, output_root, providers, probe=_media_probe, ledger=None):
        self.resolve_request = resolve_request
        self.root = Path(output_root).resolve()
        self.providers = dict(providers)
        self.probe = probe
        self.ledger = ledger

    def __call__(self, job, cancel):
        if cancel.is_set():
            return False
        request = self.resolve_request(job)
        if request.get("approved") is not True:
            raise ValueError("Explicit provider authorization required")
        provider = self.providers.get(request["provider"])
        if provider is None:
            raise ValueError("Unregistered provider")
        budget = ExecutionBudget(**request["budget"]).validate()
        self.root.mkdir(parents=True, exist_ok=True)
        budget.authorize(self.root, request.get("estimate_microusd"))
        output = self.root / identifier(job["id"]) / identifier(job["attempt"])
        if not output.resolve().is_relative_to(self.root):
            raise ValueError("Unconfined output")
        output.mkdir(parents=True, exist_ok=False)
        if cancel.is_set():
            return False
        # Timeout must be enforced by the registered provider transport.
        if getattr(provider, "timeout", None) is None or provider.timeout > budget.max_seconds:
            raise ValueError("Provider timeout exceeds budget")
        if self.ledger is not None:
            self.ledger.reserve(job['project'], job['attempt'], request['estimate_microusd'])
        media = output / "clip.mp4"
        # Managed adapters may report the remote operation immediately and poll cooperatively.
        managed = getattr(provider, "generate_managed", None)
        if managed is not None:
            def record_operation(operation):
                if not isinstance(operation,str) or not operation or len(operation)>512:
                    raise ValueError("Invalid remote operation identifier")
                if self.ledger is not None:
                    self.ledger.record_operation(job["attempt"], request["provider"], operation)
            response = managed(request["prompt"], media, request.get("settings", {}),
                               cancel=cancel, on_operation=record_operation,
                               max_bytes=budget.max_bytes)
        else:
            response = provider.generate_clip(request["prompt"], media, request.get("settings", {}))
        if cancel.is_set() or response.get("mode") != "api":
            return False
        probe = self.probe(media)
        if probe.get("status") != "checked" or not probe.get("has_video"):
            raise ValueError("Provider output is not verified video")
        manifest = [artifact(output, "clip.mp4")]
        budget.check_output(manifest)
        # Do not expose credentials, signed URLs, or raw provider responses.
        return {"kind":"external", "provider":request["provider"],
                "output":output.relative_to(self.root).as_posix(), "manifest":manifest,
                "estimated_cost_microusd":request["estimate_microusd"], "approval":"pending"}
