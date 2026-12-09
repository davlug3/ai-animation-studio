"""Explicit local production runtime; no automatic background execution."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path
from .artifact_integrity import artifact, fingerprint, verify
from .director import inspect_plan
from .engine_adapters import NativeAdapter
from .job_store import JobStore
from .job_worker import Worker
from .production_contracts import Executor
from .production_service import ProductionService
from .project_store import ProjectStore
from .cost_ledger import CostLedger
from .provider_worker import ProviderWorker


class Runtime:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.projects = ProjectStore(self.root / "production-projects.sqlite")
        self.jobs = JobStore(self.root / "production-jobs.sqlite")
        self.service = ProductionService(self.projects, self.jobs)

    def import_native(self, project, source, expected_head=None):
        source = Path(source).resolve()
        plan = inspect_plan(source)
        manifest = [artifact(source, path) for path in sorted(plan["inputs"])]
        if {item["path"]: item["sha256"] for item in manifest} != plan["inputs"]:
            raise ValueError("Source changed during inspection")
        key = fingerprint(manifest, {}, {"kind": "native-source"})
        snapshots = self.root / "production-snapshots"
        snapshots.mkdir(exist_ok=True)
        target = snapshots / key
        if not target.resolve().is_relative_to(self.root):
            raise ValueError("Unconfined snapshot")
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=snapshots) as temp:
                staging = Path(temp) / "snapshot"
                staging.mkdir()
                for item in manifest:
                    dest = staging / item["path"]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source / item["path"], dest)
                verify(staging, manifest)
                if inspect_plan(staging)["inputs"] != plan["inputs"]:
                    raise ValueError("Snapshot dependency mismatch")
                try:
                    staging.rename(target)
                except OSError:
                    if not target.is_dir():
                        raise
        verify(target, manifest)
        document = {"kind": "native-source", "snapshot": key, "manifest": manifest}
        if expected_head is None:
            return self.projects.create(project, "native", document)
        current = self.projects.get(project)
        if current["project"]["mode"] != "native":
            raise ValueError("Project mode mismatch")
        return self.projects.save(project, expected_head, document)

    def resolve_native(self, job):
        data = self.projects.get(job["project"], job["revision"])
        document = data["revision"]["document"]
        manifest = document["manifest"]
        key = fingerprint(manifest, {}, {"kind": "native-source"})
        if document["kind"] != "native-source" or document["snapshot"] != key:
            raise ValueError("Invalid native snapshot")
        target = (self.root / "production-snapshots" / key).resolve()
        if not target.is_relative_to(self.root / "production-snapshots"):
            raise ValueError("Unconfined snapshot")
        verify(target, manifest)
        if inspect_plan(target)["inputs"] != {a["path"]: a["sha256"] for a in manifest}:
            raise ValueError("Snapshot dependency mismatch")
        return target

    def submit_native(self, project, revision):
        self.resolve_native({"project": project, "revision": revision})
        return self.service.submit(project, revision, [{"id": "render", "executor": "blender"}])

    def submit_external(self, project, revision):
        data = self.projects.get(project, revision)
        if data['project']['mode'] not in ('assisted', 'hybrid'):
            raise ValueError('External jobs require assisted or hybrid mode')
        if data['revision']['document'].get('kind') != 'external-request':
            raise ValueError('Expected external request revision')
        return self.service.submit(project, revision, [{'id':'generate','executor':'external'}])

    def run_external_once(self, providers, authorize_request, probe=None):
        """Caller supplies trusted provider registry and independent authorization policy."""
        ledger = CostLedger(self.root / 'production-costs.sqlite')
        def resolve(job):
            data = self.projects.get(job['project'], job['revision'])
            document = data['revision']['document']
            if document.get('kind') != 'external-request':
                raise ValueError('Expected external request revision')
            request = authorize_request(job, document)
            if not isinstance(request, dict) or request.get('approved') is not True:
                raise ValueError('External execution not authorized')
            return request
        kwargs = {'ledger': ledger}
        if probe is not None:
            kwargs['probe'] = probe
        adapter = ProviderWorker(resolve, self.root / 'production-attempts', providers, **kwargs)
        self.jobs.recover_expired()
        return Worker(self.jobs, {Executor.EXTERNAL: adapter}).run_once(Executor.EXTERNAL)

    def run_shared_once(self):
        from .hybrid_assembly import execute as assemble
        from .editorial_render import execute as editorial
        def execute(job,cancel):
            doc=self.projects.get(job["project"],job["revision"])["revision"]["document"]
            return (editorial if doc.get("kind")=="editorial" else assemble)(self,job,cancel)
        self.jobs.recover_expired()
        return Worker(self.jobs,{Executor.SHARED:execute}).run_once(Executor.SHARED)

    def run_native_once(self, execute=None, cache_identity=None, max_memory_bytes=None, max_file_bytes=None, aggregate_memory_bytes=None, aggregate_output_bytes=None, blender="blender", device="CPU"):
        self.jobs.recover_expired()
        from .native_cache import NativeCache
        cache = NativeCache(self.root / 'native-cache', fingerprint([], {"identity": cache_identity, "blender": blender, "device": device}, {}), device=device) if cache_identity else None
        adapter = NativeAdapter(self.resolve_native, self.root / "production-attempts", execute, register_result=True, cache=cache, max_memory_bytes=max_memory_bytes, max_file_bytes=max_file_bytes, aggregate_memory_bytes=aggregate_memory_bytes, aggregate_output_bytes=aggregate_output_bytes, blender=blender, device=device)
        return Worker(self.jobs, {Executor.BLENDER: adapter}).run_once(Executor.BLENDER)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("output"))
    sub = parser.add_subparsers(dest="command", required=True)
    imp = sub.add_parser("import-native")
    imp.add_argument("project")
    imp.add_argument("source", type=Path)
    imp.add_argument("--expected-head")
    submit = sub.add_parser("submit-native")
    submit.add_argument("project")
    submit.add_argument("revision")
    native = sub.add_parser("run-native-once")
    native.add_argument("--blender")
    native.add_argument("--device", choices=["CPU", "CUDA", "OPTIX"])
    native.add_argument("--aggregate-memory-bytes",type=int)
    native.add_argument("--aggregate-output-bytes",type=int)
    native.add_argument("--max-memory-bytes", type=int)
    native.add_argument("--max-file-bytes", type=int)
    native.add_argument("--cache-identity", help="Trusted identity covering renderer, dependencies, hardware and code")
    sub.add_parser("run-shared-once")
    sub.add_parser("projects")
    status = sub.add_parser("status")
    status.add_argument("job")
    cancel = sub.add_parser("cancel")
    cancel.add_argument("job")
    events = sub.add_parser("events")
    events.add_argument("--after", type=int, default=0)
    args = parser.parse_args()
    runtime = Runtime(args.root)
    if args.command == "import-native":
        result = {"revision": runtime.import_native(args.project, args.source, args.expected_head)}
    elif args.command == "run-shared-once":
        result = runtime.run_shared_once()
    elif args.command == "submit-native":
        result = runtime.submit_native(args.project, args.revision)
    elif args.command == "run-native-once":
        from .render_preferences import load
        preferences = load(runtime.root)
        if not (args.blender or preferences["blender"]):
            parser.error("Saved renderer unavailable; configure host runtime or override --blender")
        result = runtime.run_native_once(cache_identity=args.cache_identity, max_memory_bytes=args.max_memory_bytes, max_file_bytes=args.max_file_bytes, aggregate_memory_bytes=args.aggregate_memory_bytes, aggregate_output_bytes=args.aggregate_output_bytes, blender=args.blender or preferences["blender"], device=args.device or preferences["device"])
    elif args.command == "projects":
        result = runtime.projects.list_projects()
    elif args.command == "status":
        result = runtime.jobs.get(args.job)
    elif args.command == "cancel":
        result = {"requested": runtime.jobs.cancel(args.job)}
    else:
        result = runtime.jobs.events(args.after)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
