"""Read-only durable job API, separate from legacy routes."""
import re
from urllib.parse import parse_qs, urlsplit
from .job_store import JobStore

def dispatch_get(url, database):
    parsed = urlsplit(url)
    if parsed.path not in ("/api/production/jobs/status", "/api/production/jobs/events", "/api/production/jobs/list"):
        return None
    query = parse_qs(parsed.query)
    try:
        if not database.is_file():
            return {"error": "Durable job store not initialized"}, 404
        store = JobStore(database)
        if parsed.path.endswith("/list"):
            return {"jobs": [{k: v for k, v in row.items() if k not in ("attempt", "error")} for row in store.list_jobs(int(query.get("limit", ["100"])[0]))]}, 200
        if parsed.path.endswith("/status"):
            job = query.get("id", [""])[0]
            if not re.fullmatch("[a-f0-9]{32}", job):
                raise ValueError("Invalid job ID")
            row = store.get(job)
            if row is None:
                return {"error": "Unknown job"}, 404
            return {"job": {k: v for k, v in row.items()
                            if k not in ("attempt", "error")}}, 200
        after = int(query.get("after", ["0"])[0])
        limit = int(query.get("limit", ["100"])[0])
        if after < 0:
            raise ValueError("Invalid cursor")
        events = [{k: v for k, v in e.items() if k != "attempt"}
                  for e in store.events(after, limit)]
        return {"events": events, "next_cursor": events[-1]["seq"] if events else after}, 200
    except ValueError as exc:
        return {"error": str(exc)}, 400

POST_ROUTES = {"/api/production/quality/propose", "/api/production/quality/apply", "/api/production/quality/compare", "/api/production/quality/vision", "/api/production/render-settings", "/api/production/render-settings/probe", "/api/production/jobs/submit", "/api/production/jobs/cancel",
               "/api/production/jobs/retry", "/api/production/import", "/api/production/revise", "/api/production/link", "/api/production/review", "/api/production/retime", "/api/production/hybrid/native", "/api/production/hybrid/assemble", "/api/production/assets/publish", "/api/production/assets/publish-native", "/api/production/assets/import-native", "/api/production/assets/reuse", "/api/production/assets/import-assisted", "/api/production/assets/convert", "/api/production/assets/generate-preview", "/api/production/director/request", "/api/production/director/save", "/api/production/director/approve", "/api/production/director/generate", "/api/production/director/native-request", "/api/production/director/compile", "/api/production/director/assisted-handoff", "/api/production/editorial/inspect", "/api/production/editorial/save", "/api/production/editorial/submit", "/api/production/editorial/waveform"}

def dispatch_post(path, data, root, repository=None):
    if path not in POST_ROUTES:
        return None
    import sqlite3
    from .production_runtime import Runtime
    try:
        if not isinstance(data, dict):
            raise ValueError("Expected object")
        if path.startswith("/api/production/render-settings"):
            from .render_preferences import save, discover
            if path.endswith("/probe"): return discover(data.get("runtime","linux")), 200
            return save(root, data["device"], data.get("runtime","linux")), 200
        if path.startswith('/api/production/director/'):
            from . import director_planning as planning
            from . import director_handoff as handoff
            from .providers import ProviderError
            if path.endswith('/generate'):
                try:return handoff.generate(root,data),200
                except ProviderError:return {"error":"Configured planning provider unavailable or incomplete"},422
            if path.endswith('/native-request'):
                return handoff.native_request(root,data["name"],data["revision"]),200
            if path.endswith('/compile'):
                return {"revision":handoff.compile_native(Runtime(root),data["name"],data["revision"],data["project"],data["response"],data.get("bindings",[]))},201
            if path.endswith('/assisted-handoff'):
                return handoff.assisted_handoff(Runtime(root),data["name"],data["revision"],data["project"],data["session"],data.get("native_project")),201
            if path.endswith('/request'):
                return planning.request(root,data["brief"]),200
            if path.endswith('/save'):
                return {"revision":planning.save(root,data["name"],data["brief"],data["plan"],data.get("expected_head"))},201
            if path.endswith('/approve'):
                return {"revision":planning.approve(root,data["name"],data["revision"],data["note"])},201
        if path == "/api/production/quality/vision":
            from .vision_quality import review
            from .providers import ProviderError
            try:return review(root,data["job"],data["frames"]),200
            except ProviderError:return {"error":"Vision provider unavailable or incomplete"},422
        runtime = Runtime(root)
        if path.startswith("/api/production/quality/"):
            from . import quality_repair
            if path.endswith("/propose"):return quality_repair.propose(runtime,data["job"],data["shot"]),200
            if path.endswith("/apply"):return {"revision":quality_repair.apply(runtime,data["job"],data["shot"],data["token"])},201
            if path.endswith("/compare"):return quality_repair.compare(runtime,data["baseline"],data["candidate"],data["shot"]),200

        if path.startswith('/api/production/editorial/'):
            from . import editorial
            import subprocess
            try:
                if path.endswith('/waveform'):
                    from .editorial_extras import waveform
                    return waveform(runtime,data["source"],data["start"],data["frames"],data["fps"]),200
                if path.endswith('/inspect'):return editorial.inspect(runtime,data["source"]),200
                if path.endswith('/save'):return {"revision":editorial.save(runtime,data["project"],data["timeline"],data.get("expected_head"))},201
                if path.endswith('/submit'):return {"jobs":editorial.submit(runtime,data["project"],data["revision"])},202
            except subprocess.SubprocessError:
                return {"error":"Media probing failed"},422
        if path in ('/api/production/assets/convert','/api/production/assets/generate-preview'):
            from .asset_derivatives import convert,generate_preview
            import subprocess
            try:
                operation=convert if path.endswith('/convert') else generate_preview
                return operation(root,data["asset"],data["version"],data["path"] if path.endswith('/convert') else data["entry"],data["derived"]),201
            except (RuntimeError,subprocess.SubprocessError) as exc:
                return {"error":"Local Blender derivative failed; check supported format and installed Blender"},422
        if path == '/api/production/assets/reuse':
            from .asset_reuse import reuse
            return {"revision":reuse(runtime,data["project"],data["revision"],data["asset"],data["version"],data["entry"],data["scene"],data["instance"],data.get("material_target"))},201
        if path == '/api/production/assets/import-assisted':
            from .asset_media import import_assisted
            return import_assisted(root,data),201
        if path == '/api/production/assets/publish':
            from .asset_library_api import publish_inbox
            return publish_inbox(root,data),201
        if path == '/api/production/assets/publish-native':
            from .asset_library_api import publish_native
            return publish_native(runtime,data["project"],data["revision"],data["asset"],data["title"]),201
        if path == '/api/production/assets/import-native':
            from .asset_library import AssetLibrary
            bundle,row=AssetLibrary(root).resolve(data["asset"],data["version"])
            if row["kind"]!="catalog":raise ValueError("Native catalog required")
            return {"revision":runtime.import_native(data["project"],bundle)},201
        if path == '/api/production/retime':
            from .shot_edit import retime_keyed_shot
            return {"shot":retime_keyed_shot(data["shot"],data["frames"])},200
        if path == '/api/production/hybrid/assemble':
            from .hybrid_assembly import create_assembly,submit
            revision=create_assembly(runtime,data["project"],data["revision"],data["clips"])
            return {"revision":revision,"jobs":submit(runtime,data["project"],revision)},202
        if path == '/api/production/hybrid/native':
            from .workspace_api import queue_linked_native
            return {"jobs":queue_linked_native(runtime,data["project"],data["revision"])},202
        if path == '/api/production/link':
            from .workspace_api import create_linked
            return {'revision':create_linked(runtime,data['project'],data['mode'],data['session'],data.get('native_project'))},201
        if path == '/api/production/review':
            from .visual_review import record
            return record(root,data['id'],data['decision'],data['note']),201
        if path == '/api/production/import':
            from .workspace_api import import_project
            if repository is None: raise ValueError('Source root unavailable')
            return {'revision':import_project(runtime,repository,data['project'],data['source'])},201
        if path == '/api/production/revise':
            from .workspace_api import revise
            return {'revision':revise(runtime,data['project'],data['expected_head'],data['spec'],data.get('rig_clips'))},201
        if path.endswith("/submit"):
            return {"jobs": runtime.submit_native(data["project"], data["revision"])}, 202
        job = data.get("id", "")
        if not isinstance(job, str) or not re.fullmatch("[a-f0-9]{32}", job):
            raise ValueError("Invalid job ID")
        changed = (runtime.jobs.cancel(job) if path.endswith("/cancel")
                   else runtime.jobs.retry(job, data.get("reconciled")))
        return {"changed": changed}, 200 if changed else 409
    except (ValueError, KeyError, TypeError):
        return {"error": "Invalid job request or project revision"}, 400
    except sqlite3.IntegrityError:
        return {"error": "Job already exists for this revision"}, 409
    except OSError:
        return {"error": "Production storage unavailable"}, 503

def resolve_review_artifact(url, root, with_record=False):
    """Only serve a completed job's registered, hash-verified passive media."""
    from pathlib import Path
    from .artifact_integrity import artifact
    query = parse_qs(urlsplit(url).query)
    job_id = query["id"][0]
    relative = query["path"][0]
    if not re.fullmatch("[a-f0-9]{32}", job_id):
        raise ValueError("Invalid job")
    root = Path(root).resolve()
    database = root / "production-jobs.sqlite"
    if not database.is_file():
        raise ValueError("No jobs")
    job = JobStore(database).get(job_id)
    if not job or job["state"] != "complete" or not job["result"]:
        raise ValueError("Job not complete")
    result = job["result"]
    base = (root / "production-attempts" / result["output"]).resolve()
    if not base.is_relative_to(root / "production-attempts"):
        raise ValueError("Unconfined result")
    if Path(relative).suffix.lower() not in (".png",".jpg",".jpeg",".webp",".mp4",".wav") and Path(relative).name not in ("workspace-mesh.json","visual-quality.json"):
        raise ValueError("Unsupported review type")
    expected = next((item for item in result["manifest"] if item["path"] == relative),None)
    if expected is None or artifact(base,relative) != expected:
        raise ValueError("Unverified artifact")
    return (base / relative, expected) if with_record else base / relative
