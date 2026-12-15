import json
import os
import pathlib
import subprocess
import sys
import tempfile

if (
    not __debug__
    or not sys.flags.isolated
    or os.getuid() != 1003
    or os.uname().nodename.split(".")[0] != "hermes-100"
):
    raise SystemExit("wrong host or user")
with tempfile.TemporaryDirectory(dir="/home/codefactory/.cf-pre-automation") as tmp:
    home = pathlib.Path(tmp) / ".hermes"
    home.mkdir()
    os.environ.update(HOME=tmp, HERMES_HOME=str(home))
    os.chdir(tmp)
    from hermes_cli.config import get_config_path, load_config, save_config

    assert get_config_path().parent.resolve() == home
    cfg = load_config()
    cfg["kanban"] = {
        "dispatch_profiles": ["coder", "reviewer"],
        "dispatch_in_gateway": False,
        "max_in_progress": 1,
        "review_dispatch": True,
    }
    save_config(cfg)
    for role in ["coder", "reviewer"]:
        d = home / "profiles" / role
        d.mkdir(parents=True)
        (d / "config.yaml").write_text("{}")
    from hermes_cli import kanban_db as k
    from hermes_cli import kanban_db_dispatch as disp
    from hermes_cli.kanban_db_connect import connect

    assert disp._profile_exists_fn()("coder")
    assert not disp._profile_exists_fn()("orchestrator")
    path = k.init_db()
    assert pathlib.Path(path).resolve().is_relative_to(home)
    db = connect(db_path=path)
    tid = k.create_task(
        db,
        title="Multi-file regression, local only",
        assignee="coder",
        initial_status="blocked",
        completion_contract="local-only",
        max_retries=1,
    )
    children = []
    task = rid = None

    def spawn(t, workspace, board=None):
        assert (
            t.id == tid
            and t.current_run_id
            and t.assignee in ("coder", "reviewer")
            and pathlib.Path(workspace).resolve().is_relative_to(pathlib.Path(tmp))
        )
        assert (
            t.assignee == role
            and not t.model_override
            and not t.provider_override
            and not t.goal_mode
            and (t.skills or []) == (["sdlc-review"] if role == "reviewer" else [])
            and not t.reasoning_effort
        )
        proc = subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                "/srv/code-factory-plus/adapter/pilot_turn.py",
                role,
                prompt,
            ],
            cwd=workspace,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={
                "HOME": "/home/codefactory",
                "HERMES_HOME": "/home/codefactory/.hermes",
                "PATH": "/usr/bin:/bin",
            },
        )
        children.append(proc)
        return proc.pid

    def tick():
        return disp.dispatch_once(
            db, spawn_fn=spawn, max_spawn=1, max_in_progress=1, reconcile_orphans=False
        )

    assert not tick().spawned
    assert k.unblock_task(db, tid)
    for line in sys.stdin:
        req = json.loads(line)
        role = req["role"]
        prompt = req["prompt"]
        if role == "finish":
            assert task.assignee == "reviewer" and k.complete_task(
                db, tid, summary="local tests and review passed", expected_run_id=rid
            )
            print(
                json.dumps({"status": k.get_task(db, tid).status, "id": tid}),
                flush=True,
            )
            break
        if children:
            if role == "reviewer":
                assert task.assignee == "coder" and k.request_review(
                    db,
                    tid,
                    reviewer="reviewer",
                    summary="local sandbox passed",
                    expected_run_id=rid,
                )
            else:
                assert (
                    task.assignee == "reviewer"
                    and k.request_changes(
                        db, tid, reason=req["reason"], expected_run_id=rid
                    )[0]
                )
        assert k.get_task(db, tid).assignee == role
        result = tick()
        assert len(result.spawned) == 1
        task = k.get_task(db, tid)
        assert task.assignee == role and task.worker_pid == children[-1].pid
        rid = task.current_run_id
        try:
            out, err = children[-1].communicate(timeout=110)
        except subprocess.TimeoutExpired:
            children[-1].kill()
            children[-1].wait()
            raise
        assert (
            children[-1].returncode == 0
            and out.startswith(role + " openai-codex gpt-6.3-astra ")
            and out.splitlines()[0].endswith("codex_responses 0")
        ), "role failed"
        print(
            json.dumps({"role": role, "run": rid, "result": out.split("\n", 1)[1]}),
            flush=True,
        )
    db.close()
