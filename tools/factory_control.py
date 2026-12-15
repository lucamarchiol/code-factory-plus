"""CF pilot control plane: fixed board, no shell, no model, no GitHub write credentials."""

import collections
import contextlib
import fcntl
import json
import os
import re
import socket
import sys
import tempfile
import time
from datetime import timezone
from pathlib import Path

ROOT = Path("/home/codefactory/.hermes")
BOARD = "cf-pilot"
PROJECT = "p_8fca4e4f"
REPO = "lucamarchiol/code-factory-plus-pilot"
STATE = ROOT / "cf-monitor"
ROLES = (
    "orchestrator",
    "software-architect",
    "coder",
    "reviewer",
    "orchestrator-assistant",
)


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def init():
    check(
        os.getuid() == 1003
        and socket.gethostname().split(".")[0] == "hermes-100"
        and sys.flags.isolated,
        "host/user",
    )
    os.umask(0o077)
    os.environ["HOME"] = str(ROOT.parent)
    os.environ["HERMES_HOME"] = str(ROOT)
    os.environ["HERMES_KANBAN_BOARD"] = BOARD
    sys.path.insert(0, "/srv/code-factory-plus/source/tools")
    STATE.mkdir(mode=0o700, exist_ok=True)
    check(STATE.resolve() == STATE, "state")


@contextlib.contextmanager
def board():
    from hermes_cli import kanban_db as k
    from hermes_cli.kanban_db_connect import connect

    meta = k.read_board_metadata(BOARD)
    check(
        meta["project_id"] == PROJECT
        and meta["project_profile"] == "orchestrator"
        and Path(meta["db_path"]).resolve()
        == ROOT / "kanban/boards/cf-pilot/kanban.db",
        "project binding",
    )
    with contextlib.closing(connect(board=BOARD)) as c:
        yield k, c


def github():
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(58)
        s.connect("/run/cf-pilot-observer.sock")
        data = json.loads(s.makefile("rb").readline(32768))
        if data.get("ok") is False and data.get("error") == "pilot_unavailable":
            return dict(ok=False, error="pilot_unavailable")
        check(
            data.get("ok") and abs(time.time() - data["at"]) < 90, "github unavailable"
        )
        return data


def quota():
    from agent.account_usage import _fetch_codex_account_usage_read_only
    from runtime import quota_action

    d = _fetch_codex_account_usage_read_only()
    check(d and not d.unavailable_reason, "no quota")
    windows = {
        w.label: dict(
            remaining=round(100 - w.used_percent, 3),
            reset=w.reset_at.astimezone(timezone.utc).isoformat()
            if w.reset_at
            else None,
        )
        for w in d.windows
        if w.scope == "account"
    }
    check({"Weekly", "Session"} <= windows.keys(), "incomplete quota")
    return dict(
        windows=windows,
        action=quota_action(min(x["remaining"] for x in windows.values())),
    )


def episodes(data, prior, now):
    from gates import heartbeat

    observations = {}
    for pr in data.get("github", {}).get("prs", []):
        if pr["draft"]:
            continue
        ci = pr["checks"]["cf-pilot-python"]
        review = pr["checks"]["CF Independent Review"]
        cause = (
            "pending_ci"
            if ci in ("missing", "queued", "in_progress", "pending", "waiting")
            else (
                "handoff"
                if ci == "success" and review in ("missing", "queued", "in_progress")
                else (
                    "inconsistent_effect"
                    if ci != "success" or review != "success"
                    else None
                )
            )
        )
        if cause:
            observations[str(pr["number"]) + ":" + pr["head"] + ":" + cause] = cause
    for key in data["expired"]:
        observations["expired:" + key] = "stalled"
    for key in data["errors"]:
        observations[key] = "source_error"
    active = {}
    for key, cause in observations.items():
        start = prior.get(key, {}).get("since", now)
        age = max(0, (now - start) // 60)
        active[key] = dict(
            since=start, age=age, due=heartbeat(cause, age, "new")["wakeAgent"]
        )
    return active


def sources():
    result = {"errors": []}
    for name, fn in [("quota", quota), ("github", github)]:
        try:
            result[name] = fn()
            if name == "github" and not result[name].get("ok"):
                check(
                    result[name].get("error") == "pilot_unavailable",
                    "github unavailable",
                )
                result["errors"].append("github:pilot_unavailable")
        except Exception:
            result["errors"].append(name + ":source_error")
    return result


def snapshot():
    with board() as (k, c):
        tasks = k.list_tasks(c)
        counts = dict(collections.Counter(t.status for t in tasks))
        expired = [
            t.id
            for t in tasks
            if t.status == "running"
            and t.claim_expires
            and t.claim_expires < time.time()
        ]
    result = dict(
        board=BOARD,
        project=PROJECT,
        counts=counts,
        expired=expired,
        mode="intake_only",
        errors=[],
    )
    result.update(sources())
    result["at"] = int(time.time())
    prior = {}
    if (STATE / "snapshot.json").is_file():
        prior = json.loads((STATE / "snapshot.json").read_text()).get("episodes", {})
    result["episodes"] = episodes(result, prior, result["at"])
    result["wakeAgent"] = any(x["due"] for x in result["episodes"].values()) or bool(
        expired
    )
    return result


def store(d):
    with tempfile.NamedTemporaryFile(mode="w", dir=STATE, delete=False) as f:
        json.dump(d, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, STATE / "snapshot.json")


def status():
    """Stato verificato: quota, reset UTC, board, PR e CI. intake_only non esegue feature."""
    data = json.loads((STATE / "snapshot.json").read_text())
    data["stale"] = abs(time.time() - data["at"]) > 720
    if data["stale"]:
        data["wakeAgent"] = True
    data["repository"] = REPO
    data["base"] = "dev"
    flow = Path("/opt/cf-pilot/flow.json")
    if (
        flow.exists()
        and flow.resolve() == flow
        and flow.stat().st_uid == 0
        and not flow.stat().st_mode & 0o022
    ):
        state = json.loads(flow.read_text())
        data["flow"] = state
        if (
            0 <= time.time() - state["at"] < 420
            and not data["stale"]
            and not data["errors"]
        ):
            data["mode"] = (
                (
                    "serial_feature"
                    if state.get("version") == "free-v1"
                    else "serial_catalog"
                )
                if state.get("stage") != "stopped"
                else "reconcile"
            )
        else:
            data["wakeAgent"] = True
    return data


def tasks():
    """Elenca solo ID, stato e assegnatario delle card attive del pilota."""
    with board() as (k, c):
        return [
            dict(id=t.id, status=t.status, assignee=t.assignee, run=t.current_run_id)
            for t in k.list_tasks(c)
        ]


def await_feature(task_id: str):
    """Attendi l'esito reale della card. Ripeti se pending. Non crea né avvia lavoro."""
    check(re.fullmatch("t_[a-f0-9]{8}", task_id), "task id")
    end = time.monotonic() + 80
    while True:
        state = status()
        row = next(
            (
                x
                for x in state.get("flow", {}).get("history", [])
                if x.get("id") == task_id
            ),
            {"id": task_id, "stage": "intake"},
        )
        if row["stage"] in ("done", "stopped", "refused"):
            return dict(row, pending=False)
        if time.monotonic() >= end or state["mode"] != "serial_feature":
            return dict(row, pending=True, mode=state["mode"])
        time.sleep(3)


def submit_feature(title: str, acceptance: str):
    """Consegna su dev del pilota una funzione Python di testo richiesta dall'utente, con test e review. Nessun catalogo. Dopo la ricevuta usa await_feature(task_id=id) nello stesso turno."""
    sys.path.insert(0, "/opt/cf-pilot")
    from feature_policy import admit_job, job_key

    title = " ".join(title.split())
    acceptance = " ".join(acceptance.split())
    admit_job(title, acceptance)
    key = job_key(title, acceptance)
    s = status()
    reason = s["quota"]["action"]
    check(
        s["mode"] == "serial_feature"
        and not s["expired"]
        and reason == "normal"
        and s["github"]["ok"]
        and quota()["action"] == "normal",
        "admission unavailable",
    )
    with board() as (k, c):
        prior = [
            t
            for t in k.list_tasks(c, include_archived=True)
            if t.idempotency_key == key
        ]
        check(not prior or prior[0].body == acceptance, "different contract: reconcile")
        if prior:
            check(len(prior) == 1 and prior[0].project_id == PROJECT, "ambiguous prior")
            return dict(
                id=prior[0].id,
                status=prior[0].status,
                quota=reason,
                duplicate=True,
                started=False,
            )
        tid = k.create_task(
            c,
            title=title,
            body=acceptance,
            assignee="coder",
            created_by="orchestrator",
            initial_status="blocked",
            board=BOARD,
            project_id=PROJECT,
            workspace_kind="worktree",
            branch_name="cf/" + key,
            completion_contract=REPO,
            idempotency_key=key,
            max_retries=1,
        )
        t = k.get_task(c, tid)
        check(
            t
            and t.project_id == PROJECT
            and t.assignee == "coder"
            and t.body == acceptance,
            "readback",
        )
        return dict(
            id=tid, status=t.status, quota=reason, duplicate=bool(prior), started=False
        )


def catalog_for(role):
    check(role in ROLES, "unknown role")
    directory = Path("/srv/code-factory-plus/catalog") / role / "skills"

    def procedure(name: str = "") -> str:
        """Elenca o legge skill e riferimenti del ruolo. Usa solo nomi elencati."""
        allowed = {
            p.parent.name: p
            for p in directory.rglob("SKILL.md")
            if p.resolve() == p
            and p.stat().st_uid == 0
            and not p.stat().st_mode & 0o022
        }
        if role == "software-architect":
            for ref in (
                "grilling/references/decision-policy.md",
                "grilling/references/technology-stacks.md",
                "grilling/references/wayfinder.md",
                "domain-modeling/GLOSSARY-FORMAT.md",
                "domain-modeling/ADR-FORMAT.md",
                "shape-tool/references/examples.md",
                "shape-tool/references/process.md",
                "grounded-citations/references/citation-formats.md",
                "grounded-citations/references/grounding-rationale.md",
            ):
                skill = ref.split("/", 1)[0]
                path = directory / ref
                if (
                    skill in allowed
                    and path.is_file()
                    and path.resolve() == path
                    and path.stat().st_uid == 0
                    and not path.stat().st_mode & 0o022
                ):
                    allowed[ref] = path
        if role == "orchestrator" and "cf-flow" in allowed:
            for ref in ("intake", "rounds", "integration"):
                path = allowed["cf-flow"].parent / "references" / (ref + ".md")
                if (
                    path.is_file()
                    and path.resolve() == path
                    and path.stat().st_uid == 0
                    and not path.stat().st_mode & 0o022
                ):
                    allowed["cf-flow/" + ref] = path
        if not name:
            return ", ".join(sorted(allowed))
        check(name in allowed, "not in role catalog")
        return allowed[name].read_text()[:24000]

    return procedure


def serve(role):
    from mcp.server.mcpserver import MCPServer

    check(role in ROLES, "unknown role")
    server = MCPServer("factory")
    server.tool()(status)
    server.tool()(catalog_for(role))
    if role != "orchestrator-assistant":
        server.tool()(tasks)
    if role == "orchestrator":
        server.tool()(submit_feature)
        server.tool()(await_feature)
    if role in ("software-architect", "orchestrator"):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from project_plan import register

        # The planning lane never inherits the pilot delivery permissions.
        register(server, role, board, status)
    server.run()


if __name__ == "__main__":
    init()
    if sys.argv[1] == "monitor":
        with (STATE / "monitor.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            data = snapshot()
            store(data)
            if data["wakeAgent"]:
                print(
                    json.dumps(
                        dict(
                            errors=data["errors"],
                            expired=data["expired"],
                            episodes=data["episodes"],
                        )
                    )
                )
            if data["errors"]:
                sys.exit(1)
    elif sys.argv[1] == "status":
        print(json.dumps(status()))
    else:
        serve(sys.argv[1])
