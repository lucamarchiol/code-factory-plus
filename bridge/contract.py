"""Preflight for a trusted event reader. Never pass model or webhook JSON as authoritative facts.
No external writes: a verified observation is not a request to start a queue.
"""

import re
import sqlite3

from cf2.policy import admit, fingerprint, granted, key
from cf2.worker import require


def confirm(p, offer, reply, now):
    owner = {
        "plan": "software-architect",
        "develop": "orchestrator",
        "merge": "orchestrator",
    }
    action = offer["action"]
    require(
        offer["role"] == owner.get(action)
        and action in owner
        and offer["session"]
        and offer["session"] == reply["session"]
        and offer["id"] == reply["after"] < reply["id"],
        "thread",
    )
    require(
        reply["source"] == "local"
        and reply["role"] == "user"
        and reply["outcome"] == "submitted"
        and reply["answer"] == "approved",
        "explicit interactive confirmation",
    )
    require(
        reply["action"] == action
        and reply["binding"] == offer["binding"]
        and re.fullmatch("[a-f0-9]{64}", offer["binding"]),
        "scope",
    )
    require(
        offer["at"] <= reply["at"] <= now < offer["expiry"]
        and type(reply["actor"]) is int
        and reply["actor"] in p["owners"],
        "authority",
    )
    return {
        "event": fingerprint(offer["role"], reply["session"], reply["id"]),
        "source": "desktop",
        "verified": True,
        "action": action,
        "binding": offer["binding"],
        "actor": reply["actor"],
        "at": reply["at"],
        "expiry": offer["expiry"],
    }


class GrantBook:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level="IMMEDIATE", timeout=5)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS grants(event TEXT PRIMARY KEY, digest TEXT NOT NULL)"
        )

    def close(self):
        self.db.close()

    def remember(self, *receipts):
        with self.db:
            for receipt in receipts:
                event = receipt["event"]
                digest = fingerprint(receipt)
                self.db.execute(
                    "INSERT OR IGNORE INTO grants VALUES(?,?)", (event, digest)
                )
                require(
                    self.db.execute(
                        "SELECT digest FROM grants WHERE event=?", (event,)
                    ).fetchone()
                    == (digest,),
                    "event reused for different content",
                )


def approvals(book, p, units, planning, development, now):
    require(
        units and granted(p, planning, "plan", fingerprint(p, units[0]["spec"]), now),
        "spec approval",
    )
    require(
        development.get("source") == "desktop"
        and granted(p, development, "develop", fingerprint(p, units), now)
        and planning["at"] <= development["at"],
        "development consent",
    )
    seen = set()
    jobs = []
    for unit in units:
        require(
            unit["spec"] == units[0]["spec"]
            and unit["issue"] not in seen
            and set(unit["parents"]) <= seen,
            "duplicate, stale spec or unordered dependencies",
        )
        require(
            admit(p, unit, [dict(development, binding=fingerprint(p, unit))], now)
            == "admit",
            "not eligible",
        )
        seen.add(unit["issue"])
        jobs.append(key(p["id"], unit["issue"]))
    book.remember(planning, development)
    return jobs


def dispatchable(p, unit, observed, is_ancestor):
    for issue in unit["parents"]:
        row = observed.get(issue)
        if not (
            row
            and row.get("repo") == p["id"]
            and row.get("branch") == p["branch"]
            and row.get("issue") == issue
            and row.get("verified") is True
            and row.get("closed") is True
            and re.fullmatch("[a-f0-9]{40}", row.get("commit", ""))
            and is_ancestor(row["commit"], p["base"]) is True
        ):
            return False
    return True
