"""One event per timer tick. Hermes alone acquires native claims. No legacy queue reads."""

import hashlib
import os
import re
import subprocess as sp
import sys
import time
from pathlib import Path

from cf2 import flow, worker

from . import admission as a
from .admission import BOARD, ROOT, WORK, read, require, store
from .workspace import Candidate

WORKER_ENTRY = ROOT / "live/entry.py"
ACTIVE = WORK / "active.json"
RESULT = WORK / "status.json"
SRC = Path("/srv/code-factory-plus/lab/pilot")


def next_action(job, reply):
    if not job:
        return "admit" if reply else "idle"
    stage = job["stage"]
    if stage == "running":
        return "reconcile"
    return stage if stage in ("coder", "reviewer", "ci") else "hold"


def validate(job, r):
    require(
        all(job[k] == r[k] for k in ("id", "run", "role"))
        and job["head"] == r["input"]
        and re.fullmatch("[a-f0-9]{40}", r["head"]),
        "wrong run",
    )


def emit(cut, stage, job=None, reason=None):
    d = job or {}
    result = {
        k: d[k]
        for k in (
            "revision",
            "id",
            "head",
            "run",
            "role",
            "base",
            "round",
            "event_at",
            "cards",
            "review",
            "ci_status",
        )
        if k in d
    }
    if d.get("review_head") != d.get("head"):
        result.pop("review", None)
    result.update(
        version="cf2",
        release=cut["release"],
        stage=stage,
        at=int(time.time()),
        board=BOARD,
        reason=reason,
        publication=False,
        legacy_import=False,
    )
    store(RESULT, result)
    return result


def change(job, stage, **fields):
    job.update(stage=stage, event_at=int(time.time()), **fields)
    store(ACTIVE, job)


def board():
    private = WORK / "native"
    home = private / ".hermes"
    os.chdir(private)
    os.environ.update(HOME=str(private), HERMES_HOME=str(home))
    from hermes_cli import kanban_db as k
    from hermes_cli import kanban_db_dispatch as disp
    from hermes_cli.config import get_config_path, load_config, save_config
    from hermes_cli.kanban_db_connect import connect

    require(get_config_path().parent.resolve() == home, "home")
    if not (home / "config.yaml").exists():
        save_config(
            {
                "kanban": {
                    "dispatch_in_gateway": False,
                    "dispatch_profiles": ["coder", "reviewer"],
                    "review_dispatch": True,
                    "max_in_progress": 1,
                }
            }
        )
        for role in ("coder", "reviewer"):
            worker.catalog(role)
            p = home / "profiles" / role
            p.mkdir(parents=True, exist_ok=True)
            for name in ("SOUL.md", "config.yaml"):
                (p / name).write_bytes((worker.CAT / role / name).read_bytes())
    cfg = load_config()["kanban"]
    require(
        cfg["dispatch_in_gateway"] is False
        and disp.dispatch_profile_allowlist_summary() == "coder, reviewer",
        "dispatch policy",
    )
    if not (home / "kanban/boards" / BOARD / "board.json").exists():
        k.create_board(BOARD, name="Code Factory 2.0")
    path = k.init_db(board=BOARD)
    require(
        Path(path).resolve() == home / "kanban/boards" / BOARD / "kanban.db",
        "board path",
    )
    return k, disp, connect(db_path=path)


def admit(cut, reply, k, db):
    rev, pin, mid = reply
    body = a.resolve(cut, reply)
    require(not k.list_tasks(db, include_archived=True), "reconcile existing work")
    require(a.response(cut) == reply and not ACTIVE.exists(), "changed reply")
    d = WORK / "jobs" / pin
    d.mkdir()
    store(d / "contract.json", body)
    job = {
        "revision": rev,
        "pin": pin,
        "mid": mid,
        "base": body["base"],
        "round": 1,
        "cards": [],
        "expires": int(time.time()) + 86400,
    }
    change(job, "admitting")
    for i, ticket in enumerate(body["tickets"]):
        tid = k.create_task(
            db,
            title=ticket["title"],
            body=ticket["acceptance"],
            assignee="coder",
            created_by="orchestrator",
            initial_status="blocked",
            parents=[job["cards"][n - 1] for n in ticket["parents"]],
            board=BOARD,
            idempotency_key=f"cf2-{pin}-{i}",
            completion_contract=body["repo"],
            max_retries=1,
        )
        job["cards"].append(tid)
    tid = job["cards"][0]
    repo = Candidate(d, tid)
    repo.prepare(SRC, body["branch"], body["base"])
    require(k.unblock_task(db, tid), "claim policy")
    change(job, "coder", id=tid, head=body["base"])
    return job


def binding(job):
    pin = job["pin"]
    require(re.fullmatch("[a-f0-9]{64}", pin), "scope")
    d = WORK / "jobs" / pin
    body = read(d / "contract.json")
    require(
        a.digest(body) == pin
        and body["revision"] == job["revision"]
        and body["base"] == job["base"]
        and job["id"] == job["cards"][0],
        "contract drift",
    )
    repo = Candidate(d, job["id"])
    require(repo.git("rev-parse", repo.ref) == job["head"], "head drift")
    return body, repo


def prove(job, body, repo):
    head = job["head"]
    code = read(repo.dir / f"turn-{job['coder']}.json")
    ci = read(repo.dir / ("ci-" + head + ".json"))
    flow.green(
        ci,
        code,
        head,
        repo.git("rev-parse", head + "^{tree}"),
        hashlib.sha256(body["verification"].encode()).hexdigest(),
        job["coder"],
    )
    return code, ci


def run_worker(pipe, rid):
    job = read(ACTIVE)
    require(job["stage"] == "running" and job["run"] == rid, "worker")
    body, repo = binding(job)
    role = job["role"]
    head = job["head"]
    require(role in ("coder", "reviewer"), "role")
    design = a.pp.read(a.pp.ROOT, job["revision"], job["base"])
    ticket = body["tickets"][0]
    prompt = f"Incarico CF2 {job['id']}, base {job['base']}, checkout /work di {head}, senza .git. Rispetta istruzioni e file comuni del team. Niente pubblicazione, deploy, credenziali o accessi esterni. Specifica e istruzioni di progetto:\n{design['spec']}\n{design['instructions']}\nCard: {ticket['title']}\nCriteri: {ticket['acceptance']}\nControllo: {body['verification']}"
    if role == "reviewer":
        _, ci = prove(job, body, repo)
        diff = repo.git("diff", "--no-ext-diff", job["base"], head)
        require(len(diff) <= 60000, "review size")
        prompt += f"\nVerifica indipendente senza modifiche, ripeti test e cerca controesempi. Prima riga APPROVE {head} oppure CHANGES {head} oppure BLOCKED {head}, poi motivazione. CI: {ci['output']}\nDiff:\n{diff}"
    else:
        prompt += (
            "\nProduci modifica, prove e note locali. Lascia solo i file da consegnare, temporanei in /tmp. Riscontro precedente: "
            + job.get("feedback", "")
        )
    repo.load(pipe, head)
    result = worker.turn(pipe, role, prompt, WORK / "sessions")
    result.update(input=head, id=job["id"], run=rid, head=head)
    if role == "coder":
        result["head"] = repo.capture(pipe, head, rid)
    store(repo.dir / f"turn-{rid}.json", result)


def do_ci(job, pipe, k, db):
    body, repo = binding(job)
    head = job["head"]
    tid = job["id"]
    rid = job["run"]
    task = k.get_task(db, tid)
    require(
        task.current_run_id == rid
        and task.status == "running"
        and task.assignee == "coder"
        and task.claim_expires > time.time(),
        "lost claim",
    )
    dest = repo.dir / ("ci-" + head + ".json")
    script = body["verification"].encode()
    if not dest.exists():
        repo.load(pipe, head)
        code, out = pipe.send("exec", script)
        store(
            dest,
            {
                "sha": head,
                "tree": repo.git("rev-parse", head + "^{tree}"),
                "status": code,
                "script": hashlib.sha256(script).hexdigest(),
                "output": out[-3000:].decode(errors="replace"),
            },
        )
    ci = read(dest)
    job["ci_status"] = ci["status"]
    if ci["status"] == 0:
        prove(job, body, repo)
        require(
            k.request_review(
                db,
                tid,
                summary="CF2 CI " + head,
                reviewer="reviewer",
                expected_run_id=rid,
            ),
            "handoff",
        )
        change(job, "reviewer")
    else:
        require(
            k.block_task(
                db,
                tid,
                reason="CF2: CI failed, classify before retry",
                expected_run_id=rid,
            ),
            "ci hold",
        )
        change(job, "ci_failed", feedback=ci["output"])


def collect(job, k, db):
    tid = job["id"]
    rid = job["run"]
    task = k.get_task(db, tid)
    require(
        task.current_run_id == rid
        and task.assignee == job["role"]
        and task.status == "running"
        and task.claim_expires > time.time(),
        "stale run",
    )
    d = WORK / "jobs" / job["pin"]
    result = read(d / f"turn-{rid}.json")
    validate(job, result)
    if job["role"] == "coder":
        require(
            Candidate(d, tid).git("rev-parse", "refs/heads/cf2/" + tid)
            == result["head"],
            "delivery head",
        )
        change(job, "ci", coder=rid, head=result["head"], ci_status=None)
        return
    body, repo = binding(job)
    code, _ = prove(job, body, repo)
    verdict = flow.verdict(code, result, job["head"], rid)
    job["review"] = verdict
    job["review_head"] = job["head"]
    if verdict == "CHANGES" and job["round"] < 2:
        require(
            k.request_changes(
                db, tid, reason=result["summary"][:1000], expected_run_id=rid
            )[0],
            "rework",
        )
        change(job, "coder", round=job["round"] + 1, feedback=result["summary"][:2500])
        return
    stage = {
        "APPROVE": "publication_required",
        "CHANGES": "owner_required",
        "BLOCKED": "technical_hold",
    }[verdict]
    require(
        k.block_task(db, tid, reason="CF2: " + stage, expected_run_id=rid),
        "review hold",
    )
    change(job, stage)


def dispatch(job, fd, k, disp, db):
    role = job["stage"]
    body, repo = binding(job)
    tid = job["id"]
    children = []
    if role == "reviewer":
        prove(job, body, repo)

    def spawn(t, workspace, board=None):
        require(
            t.id == tid
            and t.current_run_id
            and t.assignee == role
            and t.idempotency_key == "cf2-" + job["pin"] + "-0"
            and t.title == body["tickets"][0]["title"]
            and t.body == body["tickets"][0]["acceptance"]
            and t.completion_contract == body["repo"]
            and not (
                t.provider_override
                or t.reasoning_effort
                or t.model_override
                or t.goal_mode
            )
            and (t.skills or []) == (["sdlc-review"] if role == "reviewer" else [])
            and Path(workspace).resolve().is_relative_to(WORK / "native"),
            "assignment",
        )
        change(job, "running", run=t.current_run_id, role=role)
        env = {
            "HOME": str(a.HOME.parent),
            "HERMES_HOME": str(a.HOME),
            "PATH": "/usr/bin:/bin",
            "TMPDIR": str(WORK / "sessions"),
        }
        p = sp.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                str(WORKER_ENTRY),
                "worker",
                str(fd),
                str(t.current_run_id),
            ],
            pass_fds=(fd,),
            env=env,
            cwd=WORK,
        )
        children.append(p)
        return p.pid

    result = disp.dispatch_once(
        db,
        board=BOARD,
        spawn_fn=spawn,
        max_spawn=1,
        max_in_progress=1,
        reconcile_orphans=False,
    )
    require(
        len(result.spawned) == 1
        and len(children) == 1
        and k.get_task(db, tid).worker_pid == children[0].pid,
        "dispatch",
    )
    if children[0].wait(timeout=250) != 0:
        k.block_task(
            db, tid, reason="CF2 worker: verify receipts", expected_run_id=job["run"]
        )
        change(job, "technical_hold")
        return
    collect(job, k, db)


def tick(cut, fd):
    from cf2.space import Pipe

    job = read(ACTIVE) if ACTIVE.is_file() else None
    reply = None if job else a.response(cut)
    action = next_action(job, reply)
    if action == "idle":
        emit(cut, "idle")
        return 0
    if action == "hold":
        emit(cut, job["stage"], job)
        return 0
    if action == "admit":
        try:
            a.resolve(cut, reply)
            k, disp, db = board()
            job = admit(cut, reply, k, db)
        except (ValueError, TypeError, KeyError, OSError) as exc:
            cause = "quota" if str(exc) == "quota" else "scope_or_prerequisite"
            emit(cut, "rejected", {"revision": reply[0]}, cause)
            return 0
        emit(cut, job["stage"], job)
        return 0
    if action == "reconcile":
        k, disp, db = board()
        try:
            collect(job, k, db)
        except (
            ValueError,
            KeyError,
            OSError,
            TypeError,
            RuntimeError,
            sp.SubprocessError,
        ):
            emit(cut, "reconcile", job, "verify_worker_and_receipts")
            return 0
        emit(cut, job["stage"], job)
        return 0
    if time.time() > job["expires"]:
        emit(cut, "expired", job, "new_decision_required")
        return 0
    try:
        mon = a.monitor()
    except (OSError, ValueError, KeyError):
        emit(cut, "technical_hold", job, "monitor")
        return 0
    if mon["github"]["dev"] != job["base"]:
        emit(cut, "reconcile", job, "base_changed")
        return 0
    if mon["quota"]["action"] != "normal":
        emit(cut, "technical_hold", job, "quota")
        return 0
    if fd is None:
        return 73
    k, disp, db = board()
    emit(cut, action, job)
    if action == "ci":
        do_ci(job, Pipe(fd), k, db)
    else:
        dispatch(job, fd, k, disp, db)
    emit(cut, job["stage"], job)
    return 0
