"""Offline rehearsal only. Never executes restored schedulers, touches /opt or rewrites a board."""

import fcntl
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile

from cf2.repository import Repo
from cf2.worker import require

from .attest import attest


class Selector:
    def __init__(self, path):
        self.dir = path
        self.file = path / "selected.json"

    def pin(self, slot):
        require(slot in ("pilot", "native"), "slot")
        src = self.dir / (slot + ".tar")
        require(not src.is_symlink() and src.is_file(), "release")
        return {"slot": slot, "sha256": hashlib.sha256(src.read_bytes()).hexdigest()}

    def current(self):
        return json.loads(self.file.read_bytes()) if self.file.exists() else None

    def select(self, old, new, *, active):
        with (self.dir / "switch.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            require(
                active == 0 and self.current() == old and self.pin(new["slot"]) == new,
                "busy, stale or corrupt",
            )
            if old:
                require(self.pin(old["slot"]) == old, "old release mismatch")
            with tempfile.NamedTemporaryFile(
                mode="w", dir=self.dir, delete=False
            ) as tmp:
                json.dump(new, tmp)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name, self.file)
            require(self.current() == new, "readback")

    def payload(self):
        pin = self.current()
        require(pin and pin == self.pin(pin["slot"]), "pin")
        raw = (self.dir / (pin["slot"] + ".tar")).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == pin["sha256"], "drift")
        return raw


def readonly(path):
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def copydb(src, dest):
    source = readonly(src)
    target = sqlite3.connect(dest)
    try:
        source.backup(target)
        require(
            target.execute("pragma integrity_check").fetchone() == ("ok",), "snapshot"
        )
    finally:
        source.close()
        target.close()


def reconcile(root, slot, snapshot=False):
    for timeline in [root / "timeline.db", slot / "restore/timeline.db"]:
        db = readonly(timeline)
        try:
            require(
                not db.execute("select 1 from capacity").fetchone(), "unresolved lease"
            )
        finally:
            db.close()
    results = []
    required = []
    for path in sorted(root.glob("*/binding.json")):
        d = path.parent
        name = d.name
        case = root / "runtime/lab/cases" / name
        number = int((case / "number").read_text())
        binding = json.loads(path.read_bytes())
        board = binding["board"]
        require(board == "cf2-" + name, "board scope")
        if (case / "request.md").exists():
            case = root / "evidence" / name / "plan"
        source = d / ".hermes/kanban/boards" / board / "kanban.db"
        dest = slot / "restore" / name
        if snapshot:
            dest.mkdir(parents=True)
            copydb(source, dest / "kanban.db")
            copydb(d / "offline-port.db", dest / "offline-port.db")
            for receipt in d.glob("*.json"):
                shutil.copyfile(receipt, dest / receipt.name)
            repo = Repo(d, number)
            repo.git("bundle", "create", str(dest / "repo.bundle"), "--all")
            restored = Repo(dest, number)
            restored.git("init", "--bare", "-q", "-b", binding["branch"])
            restored.git("bundle", "verify", str(dest / "repo.bundle"))
            restored.git(
                "fetch", "-q", str(dest / "repo.bundle"), "refs/heads/*:refs/heads/*"
            )
            restored.git("fsck", "--full")
        for p, where in ((source, d), (dest / "kanban.db", dest)):
            db = readonly(p)
            try:
                require(
                    db.execute(
                        "select count(*) from tasks where current_run_id is not null or status not in ('done','archived')"
                    ).fetchone()[0]
                    == 0,
                    "unreconciled work",
                )
                require(
                    not db.execute(
                        "select 1 from task_runs where ended_at is null limit 1"
                    ).fetchone(),
                    "live run",
                )
                links = db.execute(
                    "select parent_id,status from task_links join tasks on id=parent_id where child_id=?",
                    (binding["task"],),
                ).fetchall()
                row = db.execute(
                    "select status,current_run_id,assignee from tasks where id=?",
                    (binding["task"],),
                ).fetchone()
                require(
                    db.execute(
                        "select status from tasks where id=?", (binding["parent"],)
                    ).fetchone()[0]
                    == "done",
                    "dependency",
                )
                repo = Repo(where, number)
                facts = dict(
                    binding,
                    status=row[0],
                    run=row[1],
                    role=row[2],
                    head=repo.git("rev-parse", repo.ref),
                    target=repo.git("rev-parse", binding["branch"]),
                    parents=[row[0] for row in links],
                    pending=[
                        row[0] for row in links if row[1] not in ("done", "archived")
                    ],
                )
                report, _ = attest(db, repo, facts, case, f"{name}:{number}")
                if where == d:
                    required.append(report)
                else:
                    results.append(report)
            finally:
                db.close()
    require(required and results == required, "restore differences")
    return {s["board"]: s["target"] for s in results}


def exercise(root, pipe, step, old_sha, new_sha):
    path = root / "drill"
    s = Selector(path)
    pilot = {"slot": "pilot", "sha256": old_sha}
    native = {"slot": "native", "sha256": new_sha}
    old, new = {
        "baseline": (None, pilot),
        "replace": (pilot, native),
        "rollback": (native, pilot),
    }[step]
    require(not (path / (step + ".json")).exists(), "confirmed phase")
    require(s.pin("pilot") == pilot and s.pin("native") == native, "release hashes")
    if step == "baseline" and not (path / "restore").exists():
        path.joinpath("restore").mkdir()
        copydb(root / "timeline.db", path / "restore/timeline.db")
        verified = reconcile(root, path, True)
    else:
        verified = reconcile(root, path)
    if s.current() != new:
        s.select(old, new, active=0)
    selected = s.current()
    code, _ = pipe.send("load", s.payload())
    require(code == 0, "extract")
    suite = "tools" if selected == pilot else "tests"
    code, raw = pipe.send(
        "exec", ("python3 -B -m unittest discover -s " + suite).encode()
    )
    if code or b"Ran 0 tests" in raw or b"OK" not in raw:
        raise ValueError("offline release check " + raw[-750:].decode(errors="replace"))
    evidence = {
        "selected": selected,
        "restored": verified,
        "check": raw[-230:].decode(),
        "dispatcher_started": False,
    }
    with (path / (step + ".json")).open("x") as out:
        json.dump(evidence, out)
    return evidence
