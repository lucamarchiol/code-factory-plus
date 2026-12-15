"""Production planning adapter. Never accept a v1 offer or reuse a pre-cutover message."""

import importlib.util
import json
import os
import re
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path("/home/codefactory/.hermes")
WORK = HOME / "cf2"
BOARD = "cf2-native"


def load(name):
    spec = importlib.util.spec_from_file_location(
        "cf2_" + name, ROOT / "tools" / (name + ".py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pp = load("project_plan")
require = pp.require


def digest(value):
    return pp.sha(pp.encode(value))


def contract(design, approval, tickets, verification):
    require(
        design["repository"] == pp.REPO
        and design["project"] == pp.PROJECT
        and re.fullmatch("[a-f0-9]{40}", design["base"]),
        "repository",
    )
    require(type(approval) is int and approval > 0, "planning approval")
    return {
        "version": "cf2",
        "board": BOARD,
        "repo": pp.REPO,
        "project": pp.PROJECT,
        "branch": "dev",
        "revision": digest(design),
        "approval": approval,
        "base": design["base"],
        "tickets": pp.graph(tickets),
        "verification": pp.text(verification, 1, 2000),
        "development": True,
        "publish": False,
        "merge": False,
    }


def verify(body, rev, pin, mid, water, base):
    require(
        type(mid) is int
        and mid > water
        and digest(body) == pin
        and body["revision"] == rev
        and body["base"] == base
        and body["version"] == "cf2"
        and body["board"] == BOARD
        and body["repo"] == pp.REPO
        and body["project"] == pp.PROJECT
        and body["branch"] == "dev"
        and body["publish"] is False
        and body["merge"] is False,
        "stale consent or scope",
    )
    return pin


def visible(data, release, now):
    if (
        not data
        or data.get("release") != release
        or type(data.get("at")) is not int
        or not 0 <= now - data["at"] < 240
    ):
        return {"stage": "unverified", "decision": "reconcile", "version": "cf2"}
    return data


def store(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as t:
        t.write(pp.encode(value))
        t.flush()
        os.fsync(t.fileno())
    os.replace(t.name, path)


def read(path):
    require(
        path.resolve() == path and path.is_file() and path.stat().st_size < 512000,
        "receipt",
    )
    return json.loads(path.read_bytes())


def monitor():
    row = read(HOME / "cf-monitor/snapshot.json")
    require(
        not row["errors"]
        and not row["expired"]
        and row["github"]["ok"]
        and 0 <= time.time() - row["at"] <= 720
        and row["project"] == pp.PROJECT
        and row["board"] == "cf-pilot",
        "monitor unavailable",
    )
    return row


def policy():
    path = ROOT / "deployment.json"
    require(path.stat().st_uid == 0 and not path.stat().st_mode & 0o022, "policy")
    return read(path)


def response(cut):
    with closing(
        sqlite3.connect(
            (HOME / "profiles/orchestrator/state.db").as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        row = pp.development_reply(db, time.time())
        if not row or row[2] <= cut["orchestrator"]:
            return None
        rev, pin, mid = row
        stamp = db.execute(
            "SELECT timestamp FROM messages WHERE id=?", (mid,)
        ).fetchone()[0]
        if stamp < cut["at"]:
            return None
    return rev, pin, mid


def resolve(cut, reply):
    rev, pin, mid = reply
    require(re.fullmatch("[a-f0-9]{64}", pin), "offer")
    body = read(WORK / "offers" / (pin + ".json"))
    view = monitor()
    base = view["github"]["dev"]
    verify(body, rev, pin, mid, cut["orchestrator"], base)
    design = pp.read(pp.ROOT, rev, base)
    approval = pp.receipt(rev)
    require(
        approval
        and approval > cut["architect"]
        and contract(design, approval, body["tickets"], body["verification"]) == body,
        "spec drift",
    )
    require(view["quota"]["action"] == "normal", "quota")
    return body


def plan_tasks(revision: str, tickets: list[dict], verification: str = ""):
    """CF2. Piano con title, acceptance e parents (indici precedenti da 1). verification: comando di test offline scelto per il progetto, mostrato nel riepilogo. Nessuna PR, merge o esecuzione prima del consenso."""
    require(re.fullmatch("[a-f0-9]{64}", revision), "revision")
    cut = policy()
    try:
        design = pp.read(pp.ROOT, revision, monitor()["github"]["dev"])
        approval = pp.receipt(revision)
        require(
            approval and approval > cut["architect"], "new_planning_approval_required"
        )
        require(verification.strip(), "project_verification_required")
        body = contract(design, approval, tickets, verification)
        pin = digest(body)
        pp.persist(WORK / "offers", pin + ".json", pp.encode(body))
        result = {
            "status": "awaiting_consent",
            "revision": revision,
            "started": False,
            "receipt": "CFPLAN:" + revision + ":" + pin,
            "repository": pp.REPO,
            "branch": body["branch"],
            "board": BOARD,
            "reply": "Autorizzo lo sviluppo " + pin[:12],
            "verification": verification,
            "instructions": "Riassumi piano, criteri, dipendenze, verifica, repository completo e ramo dev. CF2 esegue sviluppo, CI isolata e review, non pubblica né integra il prodotto. Mostra reply esattamente una volta e attendi la risposta diretta.",
        }
    except (ValueError, TypeError, AttributeError, OSError, KeyError) as e:
        reason = (
            str(e)
            if str(e)
            in (
                "new_planning_approval_required",
                "project_verification_required",
                "monitor unavailable",
            )
            else "invalid_or_unavailable_plan"
        )
        result = {
            "revision": revision,
            "status": "rejected",
            "reason": reason,
            "started": False,
        }
    store(
        WORK / "last-offer.json",
        {
            "at": int(time.time()),
            **{
                k: v for k, v in result.items() if k in ("revision", "status", "reason")
            },
        },
    )
    return result
