"""SQLite foundation for durable task state. No engine execution occurs here."""
from contextlib import contextmanager
from pathlib import Path
import math
import json
import sqlite3
import time
import uuid

from .production_contracts import Production


class JobStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > 2:
                raise ValueError("unsupported job database version")
            if version == 0:
                db.execute("""CREATE TABLE jobs (
                    id TEXT PRIMARY KEY, project TEXT NOT NULL,
                    revision TEXT NOT NULL, task TEXT NOT NULL,
                    executor TEXT NOT NULL, state TEXT NOT NULL,
                    attempt TEXT, lease_until REAL, error TEXT,
                    UNIQUE(project, revision, task),
                    CHECK(state IN ('queued','running','canceling','canceled',
                                    'failed','complete'))
                )""")
                db.execute("""CREATE TABLE dependencies (
                    job TEXT NOT NULL REFERENCES jobs(id),
                    prerequisite TEXT NOT NULL REFERENCES jobs(id),
                    PRIMARY KEY(job, prerequisite)
                )""")
                db.execute("""CREATE TABLE events (
                    seq INTEGER PRIMARY KEY, job TEXT NOT NULL REFERENCES jobs(id),
                    state TEXT NOT NULL, at REAL NOT NULL, attempt TEXT
                )""")
                db.execute("CREATE INDEX jobs_state ON jobs(state, lease_until)")
                db.execute("PRAGMA user_version = 1")
            if version < 2:
                db.execute("ALTER TABLE jobs ADD COLUMN result TEXT")
                db.execute("PRAGMA user_version = 2")

    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _event(db, job, state, attempt=None):
        db.execute("INSERT INTO events(job,state,at,attempt) VALUES (?,?,?,?)",
                   (job, state, time.time(), attempt))

    @staticmethod
    def _lease(seconds):
        if not math.isfinite(seconds) or not 0 < seconds <= 86400:
            raise ValueError("lease must be between 0 and 86400 seconds")
        return time.time() + seconds

    def enqueue(self, production: Production):
        order = production.execution_order()
        ids = {task: uuid.uuid4().hex for task in order}
        with self._transaction() as db:
            for task in production.tasks:
                job = ids[task.id]
                db.execute("""INSERT INTO jobs(id,project,revision,task,executor,state)
                              VALUES (?,?,?,?,?,'queued')""",
                           (job, production.project_id, production.revision_id,
                            task.id, task.executor.value))
                self._event(db, job, "queued")
            for task in production.tasks:
                db.executemany("INSERT INTO dependencies VALUES (?,?)",
                               [(ids[task.id], ids[dep]) for dep in task.dependencies])
        return ids

    def claim(self, executor, lease_seconds=60):
        """Atomically claim one ready job for the named executor."""
        with self._transaction() as db:
            row = db.execute("""SELECT j.id FROM jobs j
                WHERE j.state='queued' AND j.executor=? AND NOT EXISTS (
                    SELECT 1 FROM dependencies d JOIN jobs p ON p.id=d.prerequisite
                    WHERE d.job=j.id AND p.state!='complete')
                ORDER BY j.rowid LIMIT 1""", (executor,)).fetchone()
            if row is None:
                return None
            job, attempt = row["id"], uuid.uuid4().hex
            db.execute("""UPDATE jobs SET state='running',attempt=?,lease_until=?
                          WHERE id=?""", (attempt, self._lease(lease_seconds), job))
            self._event(db, job, "running", attempt)
            return dict(db.execute("SELECT * FROM jobs WHERE id=?", (job,)).fetchone())

    def heartbeat(self, job, attempt, lease_seconds=60):
        with self._transaction() as db:
            result = db.execute("""UPDATE jobs SET lease_until=?
                WHERE id=? AND attempt=? AND state IN ('running','canceling')
                AND lease_until>?""",
                (self._lease(lease_seconds), job, attempt, time.time()))
            return result.rowcount == 1

    def finish(self, job, attempt, success, error=None, result=None):
        """Only the current unexpired attempt may finish; cancel wins."""
        with self._transaction() as db:
            row = db.execute("""SELECT state FROM jobs WHERE id=? AND attempt=?
                AND state IN ('running','canceling') AND lease_until>?""",
                (job, attempt, time.time())).fetchone()
            if row is None:
                return False
            state = ("canceled" if row["state"] == "canceling"
                     else "complete" if success else "failed")
            body = json.dumps(result, allow_nan=False) if state == "complete" and result is not None else None
            db.execute("UPDATE jobs SET state=?,lease_until=NULL,error=?,result=? WHERE id=?",
                       (state, error if state == "failed" else None, body, job))
            self._event(db, job, state, attempt)
            return True

    def cancel(self, job):
        with self._transaction() as db:
            row = db.execute("SELECT state,attempt FROM jobs WHERE id=?", (job,)).fetchone()
            if row is None or row["state"] not in ("queued", "running"):
                return False
            state = "canceled" if row["state"] == "queued" else "canceling"
            db.execute("UPDATE jobs SET state=? WHERE id=?", (state, job))
            self._event(db, job, state, row["attempt"])
            return True

    def recover_expired(self):
        """Fail closed; an expired worker may still exist. Never auto-reexecute."""
        with self._transaction() as db:
            rows = db.execute("""SELECT id,state,attempt FROM jobs
                WHERE state IN ('running','canceling') AND lease_until<=?""",
                (time.time(),)).fetchall()
            for row in rows:
                state = "failed"
                db.execute("""UPDATE jobs SET state=?,lease_until=NULL,error=?
                    WHERE id=?""", (state, "worker lease expired; reconcile artifacts",
                                    row["id"]))
                self._event(db, row["id"], state, row["attempt"])
            return len(rows)

    def get(self, job):
        with self._transaction() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job,)).fetchone()
            return self._public_result(row) if row else None

    def events(self, after=0, limit=100):
        if not 1 <= limit <= 1000:
            raise ValueError("event limit must be between 1 and 1000")
        with self._transaction() as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM events WHERE seq>? ORDER BY seq LIMIT ?", (after, limit))]

    @staticmethod
    def _public_result(row):
        result = dict(row)
        if result["result"] is not None:
            result["result"] = json.loads(result["result"])
        return result

    def list_jobs(self, limit=100):
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid job limit")
        with self._transaction() as db:
            return [self._public_result(row) for row in db.execute(
                "SELECT * FROM jobs ORDER BY rowid DESC LIMIT ?", (limit,))]

    def retry(self, job, reconciled=False):
        """Explicit operator reconciliation required; never auto-retry side effects."""
        if reconciled is not True:
            raise ValueError("Confirm prior worker stopped and side effects reconciled")
        with self._transaction() as db:
            row = db.execute("SELECT state FROM jobs WHERE id=?", (job,)).fetchone()
            if row is None or row["state"] not in ("failed", "canceled"):
                return False
            db.execute("""UPDATE jobs SET state='queued',attempt=NULL,lease_until=NULL,
                        error=NULL,result=NULL WHERE id=?""", (job,))
            self._event(db, job, "queued")
            return True
