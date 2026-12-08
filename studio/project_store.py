"""Transactional immutable project revisions; independent of legacy file stores."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3
import uuid

from .production_contracts import Mode
from .media_contracts import identifier


def canonical(document):
    if not isinstance(document, dict):
        raise ValueError("Expected document object")
    return json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False)


class ProjectStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("Unsupported project store schema")
            if version == 0:
                db.execute("""CREATE TABLE projects (
                    id TEXT PRIMARY KEY, mode TEXT NOT NULL, head TEXT
                )""")
                db.execute("""CREATE TABLE revisions (
                    id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id),
                    parent TEXT REFERENCES revisions(id), document TEXT NOT NULL,
                    sha256 TEXT NOT NULL
                )""")
                db.execute("CREATE INDEX revisions_project ON revisions(project)")
                db.execute("PRAGMA user_version=1")

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _append(self, db, project, parent, document):
        body = canonical(document)
        revision = uuid.uuid4().hex
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
        db.execute("INSERT INTO revisions VALUES (?,?,?,?,?)",
                   (revision, project, parent, body, digest))
        db.execute("UPDATE projects SET head=? WHERE id=?", (revision, project))
        return revision

    def create(self, project, mode, document):
        identifier(project)
        mode = Mode(mode)
        with self.transaction() as db:
            db.execute("INSERT INTO projects VALUES (?,?,NULL)", (project, mode.value))
            return self._append(db, project, None, document)

    def save(self, project, expected_head, document):
        with self.transaction() as db:
            row = db.execute("SELECT head FROM projects WHERE id=?", (project,)).fetchone()
            if row is None or row["head"] != expected_head:
                raise ValueError("Project missing or revision conflict")
            return self._append(db, project, expected_head, document)

    def get(self, project, revision=None):
        with self.transaction() as db:
            row = db.execute("SELECT * FROM projects WHERE id=?", (project,)).fetchone()
            if row is None:
                raise ValueError("Unknown project")
            rev = db.execute("SELECT * FROM revisions WHERE project=? AND id=?",
                             (project, row["head"] if revision is None else revision)).fetchone()
            if rev is None:
                raise ValueError("Unknown revision")
            result = dict(rev)
            if hashlib.sha256(result["document"].encode("utf-8")).hexdigest() != result["sha256"]:
                raise ValueError("Revision integrity mismatch")
            result["document"] = json.loads(result["document"])
            return {"project": dict(row), "revision": result}

    def list_projects(self):
        with self.transaction() as db:
            return [dict(row) for row in db.execute("SELECT * FROM projects ORDER BY id")]
