"""Re-read independent Git/Kanban/CI facts; project dry-run effects separately."""

import hashlib
import json

from cf2 import flow
from cf2.actions import Port
from cf2.collaboration import credit
from cf2.worker import require


def attest(db, repo, s, case, key):
    d = repo.dir

    def read(name):
        return json.loads((d / (name + ".json")).read_bytes())

    merge = read("integration")
    head = s["head"]
    oid = s["target"]
    review = read("receipt-" + str(merge["run"]))
    require(
        s["status"] == "done"
        and s["run"] is None
        and not s["pending"]
        and s["parents"] == [s["parent"]],
        "board",
    )
    task = db.execute(
        "select idempotency_key,completion_contract from tasks where id=?", (s["task"],)
    ).fetchone()
    require(tuple(task) == (key, "local-only") and not repo.git("remote"), "binding")
    require(
        merge["oid"] == oid
        and merge["head"] == head
        and merge["target"] == s["branch"]
        and merge["base"] == s["base"],
        "integration",
    )
    require(
        repo.git("show", "-s", "--format=%P %T", oid)
        == s["base"] + " " + head + " " + merge["tree"]
        and repo.git("rev-parse", head + "^{tree}") == merge["tree"],
        "Git",
    )
    require(
        read("closed-lab-issue") == {"issue": key, "merged": oid}
        and read("post")["oid"] == oid
        and read("post")["status"] == 0,
        "post",
    )
    runs = []
    sessions = set()
    events = []
    last = None
    script = hashlib.sha256((case / "ci.sh").read_bytes()).hexdigest()
    for rid, profile, outcome, ended in db.execute(
        "select id,profile,outcome,ended_at from task_runs where task_id=? order by id",
        (s["task"],),
    ):
        turn = read(f"turn-{rid}")
        require(
            profile == turn["role"]
            and turn["run"] == rid
            and turn["session"] not in sessions
            and turn["calls"]
            and ended,
            "run",
        )
        sessions.add(turn["session"])
        row = {
            k: turn[k]
            for k in (
                "session",
                "role",
                "input",
                "run",
                "model",
                "effort",
                "api_calls",
                "at",
            )
        }
        row.update(tools=len(turn["calls"]), outcome=outcome, ended=ended)
        runs.append(row)
        if not (d / f"receipt-{rid}.json").exists():
            require(outcome == "blocked", "missing receipt")
            continue
        receipt = read(f"receipt-{rid}")
        sha = receipt["head"]
        row["head"] = sha
        require(receipt == dict(turn, head=sha), "receipt mismatch")
        if profile == "coder":
            require(
                repo.git("show", "-s", "--format=%P", sha) == turn["input"], "parent"
            )
            ci = read("ci-" + sha)
            row["ci"] = ci["status"]
            events.append(("deliver", sha, credit(receipt)))
            require(
                ci["script"] == script
                and ci["sha"] == sha
                and ci["tree"] == repo.git("rev-parse", sha + "^{tree}"),
                "CI source",
            )
            if outcome == "review_requested":
                flow.green(ci, receipt, sha, ci["tree"], script, rid)
                last = receipt
                require(
                    read("handoff-" + sha)
                    == {"coder": rid, "task": s["task"], "sha": sha},
                    "handoff",
                )
            else:
                require(outcome == "blocked", "state")
        else:
            require(last and last["head"] == sha, "review before CI")
            row["verdict"] = flow.verdict(last, receipt, sha, rid)
            events.append(("review", sha, row["verdict"]))
            require(
                {"changes_requested": "CHANGES", "completed": "APPROVE"}.get(outcome)
                == row["verdict"],
                "verdict",
            )
    require(
        runs
        and runs[-1]["run"] == merge["run"]
        and runs[-1]["outcome"] == "completed"
        and review["head"] == head,
        "closure",
    )
    return dict(
        s,
        runs=runs,
        tree=merge["tree"],
        post=read("post")["digest"],
        source="local-only",
        ended=runs[-1]["ended"],
    ), events


def simulate(path, key, report, events):
    require(not path.exists(), "already projected")
    port = Port(path)
    try:
        issue = port.issue(key, report["base"])
        port.card(key, report["task"])
        ids = set()
        verdicts = []
        for action, sha, value in events:
            if action == "deliver":
                ids.add(port.deliver(key, sha, value))
            else:
                verdicts.append(port.review(key, sha, value))
        require(len(ids) == 1 and len(verdicts) > 0, "duplicate")
        return {
            "fixture": True,
            "key": key,
            "issue_row": issue,
            "pr_rows": len(ids),
            "review_rows": len(verdicts),
            "last_note": port.threads(key)[0],
        }
    finally:
        port.close()
