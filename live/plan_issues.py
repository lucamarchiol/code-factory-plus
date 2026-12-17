"""Publish immutable task plans, not arbitrary issue bodies or execution requests."""

import json
import re
import secrets
import sqlite3
import time

from live.private_create import digest, encode, require
from live.project_github import IssueInterrupted, validate_outgoing


class Conflict(Exception):
    """The remote and the durable journal do not identify one exact effect."""


class NotVisible(Conflict):
    """Reserved, but no verified result yet. Retry reads only."""


def verify(ok):
    if not ok:
        raise Conflict


def render(plan, task, scope):
    key = task["id"]
    title = f"[{key}] {task['title']}"
    require(title.isprintable() and len(title) <= 256, "invalid issue title")
    contracts = plan["breakdown"]["contracts"]
    sections = [
        ("Risultato", [task["delivers"]]),
        ("Requisiti", task["requirements"]),
        ("Contratti", [f"{k}: {contracts[k]}" for k in task["contracts"]]),
        ("Dipende da", task["depends_on"]),
        ("Criteri di accettazione", task["acceptance"]),
        ("Verifica", [task["verification"]]),
        ("Contesto", task["context"]),
    ]
    parts = [
        f"## {name}\n" + "\n".join("- " + item for item in items)
        for name, items in sections
        if items
    ]
    parts.append(
        f"Task `{key}` · Piano `{plan['plan_id']}` · Revisione `{plan['revision']}` · Commit `{plan['commit']}`"
    )
    body = "\n\n".join(parts).replace("\r\n", "\n").strip()
    require(
        len(body.encode()) <= 64000
        and "<!-- factory:" not in body
        and "\x00" not in body
        and "\r" not in body,
        "invalid issue body",
    )
    validate_outgoing(title, body)
    marker = "<!-- factory:" + scope + ":" + digest(key) + ":"
    return title, body, marker


def identity(row, repo):
    n = row["number"]
    verify(all(type(v) is int and v > 0 for v in (n, row["id"])))
    verify("pull_request" not in row and row["state"] in ("open", "closed"))
    verify(
        row["html_url"] == f"https://github.com/{repo}/issues/{n}"
        and row["repository_url"] == f"https://api.github.com/repos/{repo}"
    )
    return {"number": n, "id": row["id"], "url": row["html_url"]}


class Batch:
    def __init__(self, factory, plan, pub):
        self.db = factory.db
        self.plan = plan
        self.repo = plan["repository"]
        self.pub = pub
        self.scope = digest(encode([pub["repository_id"], plan["plan_id"]]))
        self.docs = {
            task["id"]: render(plan, task, self.scope) for task in plan["tasks"]
        }
        self.edges = [(t["id"], p) for t in plan["tasks"] for p in t["depends_on"]]

    def reserve(self, effect, mid):
        # Autocommit BEFORE sending. Never reclaim a reservation on a missing response.
        nonce = secrets.token_hex(16)
        self.db.execute(
            "INSERT INTO issue_effects(scope,effect,nonce,message) VALUES (?,?,?,?)",
            (self.scope, encode(effect), nonce, mid),
        )
        return nonce

    def record(self, effect, value):
        try:
            self.db.execute(
                "UPDATE issue_effects SET receipt=? WHERE scope=? AND effect=? AND receipt IS NULL",
                (encode(value), self.scope, encode(effect)),
            )
        except sqlite3.IntegrityError:
            raise Conflict("issue_already_bound") from None

    def payload(self, k, nonce):
        title, body, marker = self.docs[k]
        return title, f"{body}\n\n{marker}{nonce} -->"

    def blockers(self, remote, items, child):
        # One traversal for every parent of this child. Commit positive evidence
        # as it arrives, but infer absence only after the last page.
        parents = [parent for task, parent in self.edges if task == child]
        expected = {items[p]["id"]: p for p in parents if p in items}
        present = set()
        if child in items and expected:
            for row in remote.blockers(items[child]["number"]):
                parent = expected.get(row["id"])
                if parent is None:
                    continue
                verify(identity(row, self.repo) == items[parent])
                present.add(parent)
                self.db.execute(
                    "INSERT INTO issue_effects(scope,effect,nonce,receipt,message) "
                    "VALUES (?,?,'observed',?,0) ON CONFLICT(scope,effect) DO UPDATE "
                    "SET receipt=excluded.receipt WHERE issue_effects.receipt IS NULL",
                    (self.scope, encode([child, parent]), encode(True)),
                )
        for parent in parents:
            if parent not in present:
                saved = self.db.execute(
                    "SELECT receipt FROM issue_effects WHERE scope=? AND effect=?",
                    (self.scope, encode([child, parent])),
                ).fetchone()
                if saved and saved[0] is None:
                    raise NotVisible("dependency_pending", child, parent)
                if saved:
                    raise Conflict("dependency_missing", child, parent)
        return present

    def inspect(self, remote):
        saved = {
            tuple(json.loads(x["effect"])): x
            for x in self.db.execute(
                "SELECT * FROM issue_effects WHERE scope=?", (self.scope,)
            )
        }
        found = {}
        equivalent = set()
        by_marker = {marker: k for k, (_, _, marker) in self.docs.items()}
        titles = {title for title, _, _ in self.docs.values()}
        for row in remote.issues():
            body = row["body"] or ""
            if "<!-- factory:" + self.scope + ":" not in body:
                verify(row["title"] not in titles)
                continue
            k = by_marker.get(body.rsplit("\n", 1)[-1].rsplit(":", 1)[0] + ":")
            verify(k is not None and k not in found and (k,) in saved)
            old = saved[(k,)]
            verify((row["title"], body) == self.payload(k, old["nonce"]))
            item = identity(row, self.repo)
            if old["receipt"] is not None:
                verify(old["receipt"] == encode(item))
            if not remote.authored_by_app(row):
                equivalent.add(k)
            found[k] = item
        verify(len({v["id"] for v in found.values()}) == len(found))
        verify(len({v["number"] for v in found.values()}) == len(found))
        # Pin lost replies after ruling out duplicates, before reading dependencies.
        for k, item in found.items():
            if saved[(k,)]["receipt"] is None:
                # Equivalence is a content policy, not a claim about original authorship.
                current = remote.get_issue(item["number"])
                verify(
                    identity(current, self.repo) == item
                    and (current["title"], current["body"])
                    == self.payload(k, saved[(k,)]["nonce"])
                )
                if not remote.authored_by_app(current):
                    equivalent.add(k)
                self.record([k], item)
        missing = [k for k in self.docs if k not in found]
        for k in missing:
            if (k,) in saved:
                if saved[(k,)]["receipt"] is None:
                    raise NotVisible("issue_pending", k)
                raise Conflict("issue_missing", k)
        present = {
            child: self.blockers(remote, found, child)
            for child in dict.fromkeys(c for c, _ in self.edges)
        }
        links = [
            [child, parent]
            for child, parent in self.edges
            if parent not in present[child]
        ]
        remote.check()
        result = {
            "repository": self.repo,
            "repository_id": self.pub["repository_id"],
            "private": self.pub["private"],
            "branch": self.pub["branch"],
            "commit": self.plan["commit"],
            "revision": self.plan["revision"],
            "plan_id": self.plan["plan_id"],
            "started": False,
            "issues": found,
            "equivalent": sorted(equivalent),
            "create": missing,
            "link": links,
            "total": len(self.docs),
            "dependencies": len(self.edges),
        }
        if not missing and not links:
            return dict(result, state="published" if self.docs else "empty")
        # Bind the human response to exact payloads, visibility, known IDs and remaining work.
        fingerprint = digest(encode([result, self.docs, self.edges]))
        line = f"Confermo issue {self.repo} {self.plan['plan_id']} {fingerprint}"
        return dict(result, state="preview", confirmation=line)

    def recover(self, remote, still_approved):
        # Never retry a POST. Look up its exact effect under the same grant.
        delays = iter((0.2, 0.6))
        while True:
            remote.check()
            try:
                snapshot = self.inspect(remote)
            except NotVisible:
                delay = next(delays, None)
                if delay is None:
                    raise
                time.sleep(delay)
            else:
                verify(still_approved())
                return snapshot

    def apply(self, remote, offer, mid, still_approved):
        items = offer["issues"].copy()
        for key in offer["create"]:
            remote.check()
            nonce = self.reserve([key], mid)
            title, body = self.payload(key, nonce)
            try:
                created = remote.create_issue(title, body)
            except (IssueInterrupted, TimeoutError, ConnectionError):
                snapshot = self.recover(remote, still_approved)
                if key in snapshot["equivalent"]:
                    # No proof of App authorship: use the exact copy, but bind
                    # the remaining writes to a new offer containing its ID.
                    return snapshot
                items[key] = snapshot["issues"][key]
                continue
            item = identity(created, self.repo)
            self.record([key], item)
            current = remote.get_issue(item["number"])
            verify(
                identity(current, self.repo) == item
                and (current["title"], current["body"]) == (title, body)
            )
            items[key] = item
        for child, parent in offer["link"]:
            remote.check()
            if parent in self.blockers(remote, items, child):
                continue
            n = items[child]["number"]
            for k in (child, parent):
                current = remote.get_issue(items[k]["number"])
                nonce = self.db.execute(
                    "SELECT nonce FROM issue_effects WHERE scope=? AND effect=?",
                    (self.scope, encode([k])),
                ).fetchone()[0]
                verify(
                    identity(current, self.repo) == items[k]
                    and (current["title"], current["body"]) == self.payload(k, nonce)
                )
            self.reserve([child, parent], mid)
            try:
                remote.block(n, items[parent]["id"])
            except (IssueInterrupted, TimeoutError, ConnectionError):
                self.recover(remote, still_approved)
                continue
            verify(parent in self.blockers(remote, items, child))
        final = self.inspect(remote)
        verify(final["state"] == "published" and final["issues"] == items)
        return final


def _report(uncertain, exc):
    if not exc.args:
        return uncertain
    reason, *tasks = exc.args
    return dict(
        uncertain,
        reason=reason,
        tasks=tasks,
        retry="preview_issues" if isinstance(exc, NotVisible) else None,
    )


def sync(factory, repository, revision, plan_id, *, publish, session_id=None):
    require(
        isinstance(plan_id, str) and re.fullmatch("[a-f0-9]{64}", plan_id),
        "invalid plan",
    )
    row = factory._row(repository, revision)
    plan = factory.read_plan(repository, revision, plan_id)
    head = plan["commit"]
    require(
        row["state"] == "approved" and head == row["approved_commit"],
        "exact planning approval required",
    )
    pub = json.loads(row["publication"])
    require(pub["repository"] == repository, "stale project")
    batch = Batch(factory, plan, pub)
    uncertain = {
        "state": "reconcile_required",
        "started": False,
        "plan_id": plan_id,
        "reason": "verify_remote_effects",
    }
    try:
        with factory.api.issue_session(pub, head) as remote:
            offer = batch.inspect(remote)
    except Conflict as exc:
        return _report(uncertain, exc)
    except IssueInterrupted:
        return dict(uncertain, reason="read_interrupted", retry="preview_issues")
    if not publish or offer["state"] != "preview":
        return offer
    line = offer["confirmation"]
    mid = factory.consent("preview_issues", line, session_id)
    require(type(mid) is int and mid > 0, "confirmation_required")
    try:
        factory.db.execute(
            "INSERT INTO issue_consents(message,offer) VALUES(?,?)", (mid, line)
        )
    except sqlite3.IntegrityError:
        raise ValueError("confirmation_required") from None
    try:
        with factory.api.issue_session(pub, head, write=True) as remote:
            verify(
                batch.inspect(remote) == offer
                and factory._row(repository, revision) == row
            )
            return batch.apply(
                remote, offer, mid, lambda: factory._row(repository, revision) == row
            )
    except Conflict as exc:
        return _report(uncertain, exc)
    except Exception:  # noqa: BLE001 - including lost replies and grant revocation failure
        return uncertain
