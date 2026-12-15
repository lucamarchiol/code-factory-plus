"""Local acceptance fixture. The only task selector is Hermes dispatch_once."""

import json
import os
import re
import subprocess as sp
import sys
from pathlib import Path

from cf2 import worker
from cf2.repository import Repo
from cf2.worker import require


def save(p, data):
    with p.open("x") as out:
        json.dump(data, out, ensure_ascii=False, sort_keys=True)


def invoke(root, pipe, fd, op, slug, *args):
    require(re.fullmatch("[a-z][a-z0-9-]{1,30}", slug), "slug")
    case = root / "runtime/lab/cases" / slug
    d = root / slug
    repo = Repo(d)
    branch = (case / "branch").read_text().strip()
    issue = (case / "issue.md").read_text()
    if op == "worker":
        run, role, phase, sha = args
        require(
            run.isdigit()
            and phase in ("start", "resume", "review", "fix")
            and role in ("coder", "reviewer"),
            "request",
        )
        require(repo.git("rev-parse", "cf/42") == sha, "head")
        repo.load(pipe, sha)
        prompt = issue + "\n" + (case / (phase + ".md")).read_text() + "\nSHA " + sha
        result = worker.turn(pipe, role, prompt, root / "homes")
        result.update(input=sha, run=int(run))
        save(d / ("turn-" + run + ".json"), result)
        if role == "coder":
            result["head"] = repo.accept(pipe, sha, run)
        else:
            result["head"] = sha
        save(d / ("receipt-" + run + ".json"), result)
        return {"run": run, "session": result["session"]}
    if op == "init":
        d.mkdir()
    require(d.is_dir() and d.resolve() == d, "fixture")
    home = d / ".hermes"
    os.environ.update(HOME=str(d), HERMES_HOME=str(home))
    os.chdir(d)
    from hermes_cli import kanban_db as k
    from hermes_cli import kanban_db_dispatch as disp
    from hermes_cli.config import get_config_path, load_config, save_config
    from hermes_cli.kanban_db_connect import connect

    require(get_config_path().parent.resolve() == home, "home")
    board = "cf2-" + slug
    if op == "init":
        base = repo.init(case / "base", branch)
        save_config(
            {
                "kanban": {
                    "dispatch_in_gateway": False,
                    "dispatch_profiles": ["coder", "reviewer"],
                    "max_in_progress": 1,
                    "review_dispatch": True,
                }
            }
        )
        for role in ["coder", "reviewer"]:
            worker.catalog(role)
            target = home / "profiles" / role
            target.mkdir(parents=True, exist_ok=True)
            for name in ("config.yaml", "SOUL.md"):
                (target / name).write_bytes((worker.CAT / role / name).read_bytes())
        k.create_board(board, name="CF2 isolated " + slug)
    require(load_config()["kanban"]["dispatch_in_gateway"] is False, "gateway")
    path = k.init_db(board=board)
    require(Path(path).resolve().is_relative_to(home), "board")
    db = connect(db_path=path)
    if op == "init":
        parent = k.create_task(
            db,
            title="Baseline recorded " + base,
            assignee="orchestrator",
            initial_status="blocked",
            completion_contract="local-only",
            board=board,
            idempotency_key=slug + ":base",
        )
        tid = k.create_task(
            db,
            title=slug + " #42",
            body=issue,
            parents=[parent],
            assignee="coder",
            initial_status="blocked",
            board=board,
            completion_contract="local-only",
            idempotency_key=slug + ":42",
        )
        require(
            k.unsatisfied_parents(db, tid) and k.unblock_task(db, parent), "dependency"
        )
        t = k.claim_task(db, parent, expect_assignee="orchestrator")
        require(
            t
            and repo.git("rev-parse", branch) == base
            and k.complete_task(
                db, parent, expected_run_id=t.current_run_id, summary=base
            ),
            "base",
        )
        save(
            d / "binding.json",
            {
                "board": board,
                "task": tid,
                "base": base,
                "branch": branch,
                "parent": parent,
            },
        )
    binding = json.loads((d / "binding.json").read_text())
    tid = binding["task"]

    def state():
        t = k.get_task(db, tid)
        return dict(
            binding,
            status=t.status,
            role=t.assignee,
            run=t.current_run_id,
            head=repo.git("rev-parse", "cf/42"),
            target=repo.git("rev-parse", branch),
            pending=k.unsatisfied_parents(db, tid),
            parents=k.parent_ids(db, tid),
        )

    if op in ("init", "status"):
        return state()
    require(
        binding["board"] == board
        and state()["parents"] == [binding["parent"]]
        and not state()["pending"]
        and state()["target"] == binding["base"],
        "binding",
    )
    if op == "ci":
        head = state()["head"]
        dest = d / ("ci-" + head + ".json")
        if dest.exists():
            return json.loads(dest.read_bytes())
        repo.load(pipe, head)
        script = (case / "ci.sh").read_bytes()
        code, raw = pipe.send("exec", script)
        import hashlib

        evidence = {
            "sha": head,
            "tree": repo.git("rev-parse", head + "^{tree}"),
            "status": code,
            "digest": hashlib.sha256(raw).hexdigest(),
            "script": hashlib.sha256(script).hexdigest(),
            "output": raw.decode(errors="replace")[-1800:],
        }
        require(state()["head"] == head, "ci drift")
        save(dest, evidence)
        return evidence
    if op in ("start", "resume"):
        require(
            state()["status"] == "blocked" and state()["role"] == "coder", "new run"
        )
        head = state()["head"]
        require((op == "start") == (head == binding["base"]), "phase")
        if op == "resume":
            prev = json.loads((d / ("ci-" + head + ".json")).read_bytes())
            require(
                prev["sha"] == head and prev["status"] == 1, "require failing revision"
            )
        require(k.unblock_task(db, tid), "ready")
        children = []

        def spawn(t, workspace, board=None):
            require(
                t.id == tid
                and t.current_run_id
                and t.assignee == "coder"
                and not (
                    t.model_override
                    or t.provider_override
                    or t.goal_mode
                    or t.skills
                    or t.reasoning_effort
                ),
                "override",
            )
            require(Path(workspace).resolve().is_relative_to(d), "workspace")
            child = sp.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(root / "runtime/lab/entry.py"),
                    fd,
                    "worker",
                    slug,
                    str(t.current_run_id),
                    t.assignee,
                    op,
                    head,
                ],
                cwd=root,
                env={
                    "HOME": "/home/codefactory",
                    "HERMES_HOME": "/home/codefactory/.hermes",
                    "PATH": "/usr/bin:/bin",
                    "TMPDIR": str(root / "homes"),
                },
                pass_fds=(int(fd),),
            )
            children.append(child)
            return child.pid

        result = disp.dispatch_once(
            db,
            board=board,
            spawn_fn=spawn,
            max_spawn=1,
            max_in_progress=1,
            reconcile_orphans=False,
        )
        require(
            len(result.spawned) == 1 and len(children) == 1,
            "native dispatch: " + str(result)[:350],
        )
        t = k.get_task(db, tid)
        rid = t.current_run_id
        require(t.worker_pid == children[0].pid, "pid")
        rc = children[0].wait(timeout=245)
        if rc or not (d / f"receipt-{rid}.json").exists():
            k.block_task(
                db,
                tid,
                reason="technical: reconcile turn before retry",
                expected_run_id=rid,
            )
            raise ValueError("worker failed")
        receipt = json.loads((d / f"receipt-{rid}.json").read_text())
        require(receipt["head"] == state()["head"] and receipt["run"] == rid, "receipt")
        if op == "start":
            require(
                k.block_task(
                    db, tid, reason="checkpoint " + receipt["head"], expected_run_id=rid
                ),
                "pause",
            )
        return dict(
            state(),
            receipt=rid,
            summary=receipt["summary"][:850],
            calls=len(receipt["calls"]),
        )
    raise ValueError("operation")
