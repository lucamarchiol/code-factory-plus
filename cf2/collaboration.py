"""Facts in, proposed action out. No remote mutation or scheduler in this module."""

import re
import sqlite3

from .policy import fingerprint, granted, protected
from .worker import require


def gate(p, pr, head, checks, review, mandate, now):
    if not protected(p) or pr.get("complete") is not True:
        return "reconcile"
    if not (
        re.fullmatch("[a-f0-9]{40}", head)
        and pr["id"] == p["id"]
        and pr["head"] == head
        and pr["branch"] == p["branch"]
        and pr["draft"] is False
        and pr["open"] is True
    ):
        return "stale"
    for name, producer in p["checks"]:
        rows = [r for r in checks if r["name"] == name]
        if len(rows) != 1 or rows[0]["producer"] != producer or rows[0]["sha"] != head:
            return "unverified"
        if rows[0]["result"] == "failure":
            return "classify_failure"
        if rows[0]["result"] != "success":
            return "waiting_ci"
    if not review:
        return "review"
    if not (
        review["id"] == pr["id"]
        and review["number"] == pr["number"]
        and review["producer"] == p["review"]
        and review["sha"] == head
    ):
        return "reconcile"
    if review["verdict"] == "CHANGES":
        return "changes"
    if review["verdict"] != "APPROVE" or review.get("counts") is not True:
        return "unverified"
    if pr["author"] != p["delivery"] or pr["source"] != "cf/" + str(pr["issue"]):
        return "owner"
    return "merge" if granted(p, mandate, "merge", fingerprint(p, pr), now) else "owner"


def integrated(pr, tree, observed):
    return (
        all(observed.get(k) is True for k in ("merged", "on_target", "closed", "post"))
        and all(
            observed.get(k) == pr[k]
            for k in ("id", "number", "head", "branch", "issue")
        )
        and observed.get("parent") == pr["base"]
        and observed.get("tree") == tree
        and bool(re.fullmatch("[a-f0-9]{40}", observed.get("commit", "")))
    )


def credit(receipt):
    if receipt["role"] == "human":
        return ""
    require(
        receipt["role"] in ("coder", "reviewer", "orchestrator", "software-architect")
        and re.fullmatch("[a-f0-9]{40}", receipt["head"]),
        "contribution",
    )
    parts = [receipt["head"], receipt["role"]]
    for key in ("model", "effort"):
        if receipt.get(key):
            require(re.fullmatch(r"[A-Za-z0-9._/-]+", receipt[key]), "attribution")
            parts.append(key + "=" + receipt[key])
    return " · ".join(parts)


class Effects:
    """Private receipts only. One row per stable effect. An uncertain reply never re-sends."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=5, isolation_level="IMMEDIATE")
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS effects(job TEXT,action TEXT,scope TEXT,result TEXT,PRIMARY KEY(job,action));\nCREATE TABLE IF NOT EXISTS negative(job TEXT,head TEXT,kind TEXT,PRIMARY KEY(job,head));"
        )

    def close(self):
        self.db.close()

    def reserve(self, job, action, scope):
        with self.db:
            if self.db.execute(
                "INSERT OR IGNORE INTO effects VALUES(?,?,?,NULL)", (job, action, scope)
            ).rowcount:
                return "send"
            old, result = self.db.execute(
                "SELECT scope,result FROM effects WHERE job=? AND action=?",
                (job, action),
            ).fetchone()
            require(old == scope, "scope changed")
            return "observed" if result else "reconcile"

    def confirm(self, job, action, scope, result):
        require(result, "missing proof")
        with self.db:
            ok = self.db.execute(
                "UPDATE effects SET result=? WHERE job=? AND action=? AND scope=? AND (result IS NULL OR result=?)",
                (result, job, action, scope, result),
            ).rowcount
            require(ok == 1, "receipt mismatch")

    def reject(self, job, head, kind):
        require(kind in ("technical", "ci", "review", "conflict"), "cause")
        with self.db:
            if kind != "technical":
                self.db.execute(
                    "INSERT OR IGNORE INTO negative VALUES(?,?,?)", (job, head, kind)
                )
            return self.db.execute(
                "SELECT COUNT(*) FROM negative WHERE job=?", (job,)
            ).fetchone()[0]
