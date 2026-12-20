"""Patient queue backed by SQLite.

One file, no server, survives power cuts - which matters more
in a rural clinic than any fancy architecture. The queue
re-prioritises itself: order is always computed from score and
waiting time, never stored as a fixed position.
"""

import json
import sqlite3
import time

# a patient gains this many priority points per minute waited,
# so nobody with a medium score waits forever behind new arrivals
AGING_PER_MINUTE = 0.15

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER,
    sex TEXT,
    raw_text TEXT,
    symptoms TEXT,
    level TEXT,
    score REAL,
    top_condition TEXT,
    reasons TEXT,
    arrived_at REAL,
    status TEXT DEFAULT 'waiting'
)
"""


class Queue:
    def __init__(self, db_path="nadi.db"):
        self.db = sqlite3.connect(db_path)
        self.db.row_factory = sqlite3.Row
        self.db.execute(SCHEMA)
        self.db.commit()

    def add(self, name, parsed, assessment, arrived_at=None):
        cur = self.db.execute(
            "INSERT INTO patients (name, age, sex, raw_text, symptoms,"
            " level, score, top_condition, reasons, arrived_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (str(name)[:80], parsed.age, parsed.sex,
             str(parsed.raw)[:1000],
             json.dumps(sorted(parsed.symptoms)), assessment.level,
             assessment.score,
             assessment.top[0].name if assessment.top[0] else None,
             json.dumps(assessment.reasons),
             arrived_at if arrived_at is not None else time.time()))
        self.db.commit()
        return cur.lastrowid

    def waiting(self, now=None):
        now = now if now is not None else time.time()
        rows = self.db.execute(
            "SELECT * FROM patients WHERE status = 'waiting'").fetchall()
        patients = [dict(r) for r in rows]
        for p in patients:
            waited_min = max(0.0, (now - p["arrived_at"]) / 60)
            p["waited_min"] = round(waited_min)
            p["effective_score"] = round(
                p["score"] + waited_min * AGING_PER_MINUTE, 1)
            p["symptoms"] = json.loads(p["symptoms"] or "[]")
            p["reasons"] = json.loads(p["reasons"] or "[]")
        # urgent first; ties broken by who arrived first
        patients.sort(key=lambda p: (-p["effective_score"],
                                     p["arrived_at"]))
        for i, p in enumerate(patients, 1):
            p["position"] = i
        return patients

    def next_patient(self, now=None):
        waiting = self.waiting(now)
        return waiting[0] if waiting else None

    def mark_done(self, patient_id):
        cur = self.db.execute(
            "UPDATE patients SET status = 'done' WHERE id = ?",
            (patient_id,))
        self.db.commit()
        return cur.rowcount > 0

    def counts(self):
        rows = self.db.execute(
            "SELECT level, COUNT(*) AS n FROM patients"
            " WHERE status = 'waiting' GROUP BY level").fetchall()
        return {r["level"]: r["n"] for r in rows}

    def close(self):
        self.db.close()
