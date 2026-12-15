"""Private revision-scoped events; sanitized read-side projection without a poller."""

import re
import sqlite3

from .worker import require

DECISIONS = {
    "awaiting": "owner",
    "consented": "admission",
    "rejected": "correct_scope",
    "admitted": "none",
    "running": "none",
    "technical": "restore_environment",
    "negative": "coder",
    "triage": "architect",
    "review": "reviewer",
    "stopped": "owner",
    "done": "none",
    "unknown": "reconcile",
    "stale": "refresh",
}


class Journal:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level="IMMEDIATE", timeout=5)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS timeline(job TEXT, revision TEXT, stage TEXT, at INTEGER, cause TEXT, proof TEXT);
        CREATE INDEX IF NOT EXISTS idx ON timeline(job,revision,at);
        CREATE TABLE IF NOT EXISTS alarms(job TEXT, incident TEXT, state TEXT, receipt TEXT, PRIMARY KEY(job,incident));
        CREATE TABLE IF NOT EXISTS capacity(singleton INTEGER PRIMARY KEY, job TEXT, run TEXT);
        """)

    def assess(self, job, rev, project, unit, events, now):
        from .policy import admit, key

        try:
            decision = admit(project, unit, events, now)
            if decision == "admit":
                require(
                    job == key(project["id"], unit["issue"])
                    and rev == unit["revision"],
                    "scope",
                )
        except (ValueError, TypeError, KeyError):
            decision = "incomplete"
        stage, cause = {
            "admit": ("admitted", "known"),
            "note": ("awaiting", "input"),
            "coordinate": ("stopped", "input"),
            "incomplete": ("rejected", "incomplete"),
        }.get(decision, ("rejected", "scope"))
        self.record(job, rev, stage, now, cause)
        return self.view(job, rev, now)

    def close(self):
        self.db.close()

    def take(self, job, run):
        with self.db:
            return bool(
                self.db.execute(
                    "INSERT OR IGNORE INTO capacity VALUES(1,?,?)", (job, run)
                ).rowcount
            )

    def release(self, job, run):
        with self.db:
            require(
                self.db.execute(
                    "DELETE FROM capacity WHERE singleton=1 AND job=? AND run=?",
                    (job, run),
                ).rowcount
                == 1,
                "stale lease",
            )

    def record(self, job, revision, stage, at, cause, proof=None):
        require(
            stage in DECISIONS
            and cause
            in (
                "known",
                "scope",
                "quota",
                "input",
                "environment",
                "revision",
                "ci",
                "review",
                "capacity",
                "incomplete",
                "unconfirmed",
                "model",
            ),
            "classification",
        )
        require(type(at) is int and at >= 0 and job and revision, "time or scope")
        require(
            (stage != "done" and proof is None)
            or (stage == "done" and re.fullmatch("[a-f0-9]{40}", proof or "")),
            "integration proof",
        )
        with self.db:
            ok = self.db.execute(
                "INSERT INTO timeline SELECT ?,?,?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM timeline WHERE job=? AND revision=? AND at>?)",
                (job, revision, stage, at, cause, proof, job, revision, at),
            ).rowcount
            require(ok, "older event")

    def view(self, job, rev, now, ttl=720):
        row = self.db.execute(
            "SELECT stage,at,cause,proof FROM timeline WHERE job=? AND revision=? ORDER BY at DESC,rowid DESC LIMIT 1",
            (job, rev),
        ).fetchone()
        stage, at, cause, proof = row or ("unknown", None, "incomplete", None)
        if at is not None and (now < at or now - at > ttl):
            stage = "unknown" if now < at else "stale"
            cause = "revision"
        result = {
            "job": job,
            "revision": rev,
            "at": at,
            "stage": stage,
            "cause": cause,
            "decision": DECISIONS[stage],
        }
        if stage == "done":
            result["proof"] = proof
        return result

    def signal(self, job, incident, state):
        with self.db:
            if state == "healthy":
                self.db.execute(
                    "DELETE FROM alarms WHERE job=? AND incident=?", (job, incident)
                )
                return False
            return bool(
                self.db.execute(
                    "INSERT OR IGNORE INTO alarms VALUES(?,?,?,'uncertain')",
                    (job, incident, state),
                ).rowcount
            )

    def delivery(self, job, incident):
        row = self.db.execute(
            "SELECT receipt FROM alarms WHERE job=? AND incident=?", (job, incident)
        ).fetchone()
        return row[0] if row else None

    def ack(self, job, incident):
        with self.db:
            require(
                self.db.execute(
                    "UPDATE alarms SET receipt='delivered' WHERE job=? AND incident=?",
                    (job, incident),
                ).rowcount
                == 1,
                "unknown incident",
            )
