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

POST_ROUTES = {"/api/production/jobs/submit", "/api/production/jobs/cancel",
               "/api/production/jobs/retry"}

def dispatch_post(path, data, root):
    if path not in POST_ROUTES:
        return None
    import sqlite3
    from .production_runtime import Runtime
    try:
        if not isinstance(data, dict):
            raise ValueError("Expected object")
        runtime = Runtime(root)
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
