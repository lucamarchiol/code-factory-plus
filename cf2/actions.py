"""Offline GitHub test port. Only SQLite; never calls the live application."""

import sqlite3

from .worker import require


class Port:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level="IMMEDIATE")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS issue(id INTEGER PRIMARY KEY, job TEXT UNIQUE, feature TEXT, card TEXT);
        CREATE TABLE IF NOT EXISTS pr(id INTEGER PRIMARY KEY, job TEXT UNIQUE, head TEXT, note TEXT);
        CREATE TABLE IF NOT EXISTS thread(job TEXT, text TEXT);
        CREATE TABLE IF NOT EXISTS review(id INTEGER PRIMARY KEY, job TEXT, head TEXT, verdict TEXT, UNIQUE(job,head));
        CREATE TABLE IF NOT EXISTS revision(job TEXT, head TEXT, note TEXT, UNIQUE(job,head));
        """)

    def close(self):
        self.db.close()

    def issue(self, job, feature):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO issue(job,feature) VALUES(?,?)", (job, feature)
            )
            id, prior = self.db.execute(
                "SELECT id,feature FROM issue WHERE job=?", (job,)
            ).fetchone()
            require(prior == feature, "changed issue")
            return id

    def card(self, job, tid):
        with self.db:
            changed = self.db.execute(
                "UPDATE issue SET card=? WHERE job=? AND (card IS NULL OR card=?)",
                (tid, job, tid),
            ).rowcount
            require(changed == 1, "unknown issue or duplicate card")
            return tid

    def deliver(self, job, head, note):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO pr(job) SELECT job FROM issue WHERE job=? AND card IS NOT NULL",
                (job,),
            )
            current = self.db.execute(
                "SELECT id,head FROM pr WHERE job=?", (job,)
            ).fetchone()
            require(current, "unbound")
            fresh = self.db.execute(
                "INSERT OR IGNORE INTO revision VALUES(?,?,?)", (job, head, note)
            ).rowcount
            if fresh:
                self.db.execute(
                    "UPDATE pr SET head=?,note=? WHERE job=?", (head, note, job)
                )
            require(
                self.db.execute(
                    "SELECT head,note FROM pr WHERE job=?", (job,)
                ).fetchone()
                == (head, note),
                "late delivery",
            )
            return current[0]

    def reply(self, job, text):
        with self.db:
            self.db.execute("INSERT INTO thread VALUES(?,?)", (job, text))

    def threads(self, job):
        note = self.db.execute("SELECT note FROM pr WHERE job=?", (job,)).fetchone()[0]
        return [note] + [
            row[0]
            for row in self.db.execute(
                "SELECT text FROM thread WHERE job=? ORDER BY rowid", (job,)
            )
        ]

    def review(self, job, head, verdict):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO review(job,head,verdict) SELECT job,head,? FROM pr WHERE job=? AND head=?",
                (verdict, job, head),
            )
            result = self.db.execute(
                "SELECT r.id,r.verdict FROM review r JOIN pr p USING(job,head) WHERE r.job=? AND r.head=?",
                (job, head),
            ).fetchone()
            require(result and result[1] == verdict, "stale review")
            return result[0]
