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
            spent = db.execute("SELECT COALESCE(SUM(amount),0) FROM reservations WHERE scope=?", (scope,)).fetchone()[0]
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
            spent = db.execute("SELECT COALESCE(SUM(amount),0) FROM reservations WHERE scope=?", (scope,)).fetchone()[0]
            if spent + amount > row[0]:
                raise ValueError("Cumulative estimated cost cap exceeded")
            # Duplicate attempts fail closed; reservations survive failures and restarts.
            db.execute("INSERT INTO reservations VALUES (?,?,?)", (attempt,scope,amount))

    def summary(self, scope):
        with self.transaction() as db:
            row = db.execute("SELECT cap FROM budgets WHERE scope=?", (scope,)).fetchone()
            if row is None:
                raise ValueError("Scope not authorized")
            spent = db.execute("SELECT COALESCE(SUM(amount),0) FROM reservations WHERE scope=?", (scope,)).fetchone()[0]
            return {"cap_microusd":row[0],"reserved_microusd":spent,"remaining_microusd":row[0]-spent}
