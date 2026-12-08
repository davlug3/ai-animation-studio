"""Append-only human visual decisions bound to verified job manifests."""
import sqlite3
from pathlib import Path
from .artifact_integrity import verify, fingerprint
from .job_store import JobStore

def record(root, job_id, decision, note):
    if decision not in ("approved","rejected") or not isinstance(note,str) or not note.strip() or len(note)>4000:
        raise ValueError("Decision and review note required")
    root=Path(root).resolve()
    job=JobStore(root/"production-jobs.sqlite").get(job_id)
    if not job or job["state"]!="complete" or not job["result"]:
        raise ValueError("Completed job required")
    result=job["result"]
    output=(root/"production-attempts"/result["output"]).resolve()
    if not output.is_relative_to(root/"production-attempts"):
        raise ValueError("Unconfined output")
    verify(output,result["manifest"])
    digest=fingerprint(result["manifest"],{},{"job":job_id,"revision":job["revision"]})
    with sqlite3.connect(root/"production-reviews.sqlite") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, job TEXT, revision TEXT, digest TEXT, decision TEXT, note TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        db.execute("INSERT INTO reviews(job,revision,digest,decision,note) VALUES(?,?,?,?,?)",(job_id,job["revision"],digest,decision,note))
    return {"decision":decision,"digest":digest}

def history(root, job_id):
    path=Path(root)/"production-reviews.sqlite"
    if not path.is_file(): return []
    with sqlite3.connect(path) as db:
        db.row_factory=sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM reviews WHERE job=? ORDER BY id DESC",(job_id,))]
