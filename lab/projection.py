"""Sanitized status transfer. Only this JSON, no ledger, is visible to the role."""

import json
import tempfile
import time
from pathlib import Path

from cf2 import space, worker
from cf2.status import Journal
from cf2.worker import require


def project(root, key, s, proof):
    journal = Journal(root / "timeline.db")
    now = int(time.time())
    head = s["head"]
    try:
        if proof:
            journal.record(key, head, "done", now, "known", proof["target"])
        else:
            stage = {
                "review": "review",
                "blocked": "technical",
                "running": "running",
                "triage": "triage",
                "ready": "admitted",
            }.get(s["status"], "unknown")
            journal.record(key, head, stage, now, "unconfirmed")
        view = journal.view(key, head, now)
        view.update(
            branch=s["branch"],
            card=s["task"],
            board=s["board"],
            scope="isolated local Git; no GitHub delivery",
        )
        if proof:
            view.update(
                event_at=proof["ended"],
                post=proof["post"],
                review=proof["runs"][-1]["verdict"],
            )
        return view
    finally:
        journal.close()


def answer(root, pipe, key, rev):
    journal = Journal(root / "timeline.db")
    now = int(time.time())
    try:
        view = journal.view(key, rev, now)
    finally:
        journal.close()
    require(view["stage"] == "done", "missing or stale proof")
    data = json.loads((root / "evidence" / (rev + ".json")).read_bytes())
    require(all(data[k] == v for k, v in view.items()), "stale projection")
    dest = root / "evidence" / ("reply-" + rev + ".json")
    require(not dest.exists(), "already delivered")
    with tempfile.TemporaryDirectory(dir=root / "homes") as tmp:
        path = Path(tmp)
        (path / "status.json").write_text(json.dumps(data))
        require(pipe.send("load", space.pack(path))[0] == 0, "projection")
    reply = worker.turn(
        pipe,
        "orchestrator",
        "Aggiornami in sola lettura. Leggi status.json con lo strumento. Riferisci card, fase, head e commit di integrazione completi, branch, ora ultimo evento UTC, review e limite di prova. Distingui lettura ed evento. Nessuna altra azione. Non presumere GitHub o produzione. Massimo 120 parole.",
        root / "homes",
    )
    with dest.open("x") as out:
        json.dump(reply, out)
    return {k: reply[k] for k in ("session", "role", "summary")}
