"""Persistent, conservative estimated-cost authorization; not a billing ledger."""
import sqlite3
from pathlib import Path
from contextlib import contextmanager

class CostLedger:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS budgets (
                scope TEXT PRIMARY KEY, cap INTEGER NOT NULL CHECK(cap>=0))""")
            db.execute("""CREATE TABLE IF NOT EXISTS reservations (
                attempt TEXT PRIMARY KEY, scope TEXT NOT NULL REFERENCES budgets(scope),
                amount INTEGER NOT NULL CHECK(amount>=0))""")

        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS settlements (attempt TEXT PRIMARY KEY REFERENCES reservations(attempt), actual INTEGER NOT NULL CHECK(actual>=0), evidence TEXT NOT NULL, recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")

        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS operations (attempt TEXT PRIMARY KEY REFERENCES reservations(attempt), provider TEXT NOT NULL, operation TEXT NOT NULL)""")

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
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

    def authorize_scope(self, scope, cap):
        if not isinstance(scope, str) or not scope or type(cap) is not int or not 0 <= cap <= 10**12:
            raise ValueError("Invalid authorization")
        with self.transaction() as db:
            spent = db.execute("SELECT COALESCE(SUM(CASE WHEN s.actual IS NULL THEN r.amount ELSE s.actual END),0) FROM reservations r LEFT JOIN settlements s ON s.attempt=r.attempt WHERE r.scope=?", (scope,)).fetchone()[0]
            if cap < spent:
                raise ValueError("Cap below reserved estimates")
            db.execute("INSERT INTO budgets VALUES (?,?) ON CONFLICT(scope) DO UPDATE SET cap=excluded.cap", (scope,cap))

    def reserve(self, scope, attempt, amount):
        if type(amount) is not int or not 0 <= amount <= 10**12 or not isinstance(attempt,str) or not attempt:
            raise ValueError("Invalid reservation")
        with self.transaction() as db:
            row = db.execute("SELECT cap FROM budgets WHERE scope=?", (scope,)).fetchone()
            if row is None:
                raise ValueError("Scope not authorized")
            spent = db.execute("SELECT COALESCE(SUM(CASE WHEN s.actual IS NULL THEN r.amount ELSE s.actual END),0) FROM reservations r LEFT JOIN settlements s ON s.attempt=r.attempt WHERE r.scope=?", (scope,)).fetchone()[0]
            if spent + amount > row[0]:
                raise ValueError("Cumulative estimated cost cap exceeded")
            # Duplicate attempts fail closed; reservations survive failures and restarts.
            db.execute("INSERT INTO reservations VALUES (?,?,?)", (attempt,scope,amount))

    def summary(self, scope):
        with self.transaction() as db:
            row = db.execute("SELECT cap FROM budgets WHERE scope=?", (scope,)).fetchone()
            if row is None:
                raise ValueError("Scope not authorized")
            spent = db.execute("SELECT COALESCE(SUM(CASE WHEN s.actual IS NULL THEN r.amount ELSE s.actual END),0) FROM reservations r LEFT JOIN settlements s ON s.attempt=r.attempt WHERE r.scope=?", (scope,)).fetchone()[0]
            return {"cap_microusd":row[0],"reserved_microusd":spent,"remaining_microusd":row[0]-spent}

    def reconcile(self, attempt, actual, evidence):
        """Operator-entered final billing amount; immutable and auditable."""
        if type(actual) is not int or not 0 <= actual <= 10**12:
            raise ValueError("Invalid actual cost")
        if not isinstance(evidence,str) or not evidence.strip() or len(evidence)>256:
            raise ValueError("Billing evidence reference required")
        with self.transaction() as db:
            db.execute("INSERT INTO settlements(attempt,actual,evidence) VALUES (?,?,?)",
                       (attempt,actual,evidence))

    def audit(self, scope):
        with self.transaction() as db:
            db.row_factory=sqlite3.Row
            return [dict(row) for row in db.execute("""SELECT r.attempt,r.amount AS estimate,
                s.actual,s.evidence,s.recorded_at FROM reservations r
                LEFT JOIN settlements s ON s.attempt=r.attempt WHERE r.scope=?""",(scope,))]

    def record_operation(self, attempt, provider, operation):
        with self.transaction() as db:
            db.execute("INSERT INTO operations VALUES (?,?,?)",(attempt,provider,operation))

    def operation(self, attempt):
        with self.transaction() as db:
            row=db.execute("SELECT provider,operation FROM operations WHERE attempt=?",(attempt,)).fetchone()
            if row is None: raise ValueError("No recorded operation")
            return {"provider":row[0],"operation":row[1]}
