"""Pure policy on facts from a trusted reader. Never authenticate using issue or model text."""

import hashlib
import json
import re
from collections import defaultdict

from .worker import require


def project(intent, matches, *, owner=None, name=None, visibility=None):
    if intent == "pitch":
        return "discuss"
    if len(matches) > 1:
        return "ambiguous"
    if intent != "new":
        return "read" if matches else "not_found"
    if matches:
        return "exists"
    if not owner or not name or visibility not in ("private", "public"):
        return "clarify"
    return "draft_dev"


def key(repo_id, issue):
    require(all(type(i) is int and i > 0 for i in [repo_id, issue]), "identity")
    return f"github:{repo_id}:{issue}"


def fingerprint(*parts):
    raw = json.dumps(
        parts,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def granted(p, event, action, binding, now):
    return (
        event.get("verified") is True
        and type(event.get("actor")) is int
        and event["actor"] in p["owners"]
        and event.get("action") == action
        and event.get("binding") == binding
        and type(event.get("at")) is int
        and type(event.get("expiry")) is int
        and event["at"] <= now < event["expiry"]
        and (
            event.get("source") == "desktop"
            or (
                action == "develop"
                and event.get("source") == "github"
                and event.get("label") == "factory:approved"
                and event.get("current") is True
            )
        )
    )


def protected(p):
    return (
        p.get("protected") is True
        and bool(p.get("checks"))
        and len({n for n, _ in p["checks"]}) == len(p["checks"])
        and all(n and type(a) is int and a > 0 for n, a in p["checks"])
        and p["delivery"] != p["review"]
        and all(type(p[k]) is int and p[k] > 0 for k in ("delivery", "review", "id"))
    )


def admit(p, u, events, now):
    if u.get("human") is not False:
        return "coordinate"
    if not events:
        return "note"
    if not protected(p):
        return "protections"
    if not (
        u.get("open") is True
        and u.get("complete") is True
        and type(u.get("issue")) is int
        and u["issue"] > 0
        and u.get("accept")
        and all(
            isinstance(s, str) and s.strip()
            for s in [
                u.get("goal"),
                u.get("scope"),
                *u["accept"],
                *(p.get(k) for k in ("repo", "project", "board", "branch")),
            ]
        )
        and isinstance(u.get("parents"), list)
        and u["issue"] not in u["parents"]
        and re.fullmatch("[a-f0-9]{40}", p["base"])
        and all(re.fullmatch("[a-f0-9]{64}", u[k]) for k in ("revision", "spec"))
    ):
        return "clarify"
    return (
        "admit"
        if granted(p, events[-1], "develop", fingerprint(p, u), now)
        else "reconfirm"
    )


def classify(rows, previous=None):
    cursor = {}
    groups = defaultdict(list)
    buckets = {
        k: [] for k in ("human", "integrated", "pulls", "notes", "closed", "changed")
    }
    for r in sorted(rows, key=lambda x: x["number"]):
        num = r["number"]
        k = str(num)
        require(k not in cursor, "inconsistent pagination")
        cursor[k] = fingerprint(r)
        if cursor[k] != (previous or {}).get(k):
            buckets["changed"].append(num)
        if r.get("merged"):
            bucket = "integrated"
        elif r["state"] == "closed":
            bucket = "closed"
        elif r.get("pr"):
            bucket = "pulls"
        elif r["assignees"]:
            bucket = "human"
        else:
            bucket = "notes"
        buckets[bucket].append(num)
        if bucket in ("notes", "human"):
            groups[" ".join(r["title"].casefold().split())].append(num)
    return dict(
        buckets, cursor=cursor, duplicates=[g for g in groups.values() if len(g) > 1]
    )
