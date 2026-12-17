"""The existing role MCP names, with fresh CF2 offers and no legacy submission path."""

import json
import re
import runpy
import sys
import time

from . import admission as a


def status():
    """Factory 2.0: stato, revisione, quota e sorgente. Nessun avvio su vecchie card. Niente merge prodotto automatico."""
    now = int(time.time())
    policy = a.policy()
    try:
        mon = a.read(a.HOME / "cf-monitor/snapshot.json")
    except (OSError, ValueError):
        mon = {"errors": ["monitor"], "at": 0}
    try:
        flow = a.read(a.WORK / "status.json")
    except (OSError, ValueError):
        flow = None
    try:
        offer = a.read(a.WORK / "last-offer.json")
    except (OSError, ValueError):
        offer = None
    data = {
        k: mon[k]
        for k in ("quota", "github", "errors", "expired", "project", "at")
        if k in mon
    }
    data.update(
        stale=not 0 <= now - mon["at"] <= 720,
        mode="cf2",
        release=policy["release"],
        repository=a.pp.REPO,
        base="dev",
        board=a.BOARD,
        legacy={
            "board": "cf-pilot",
            "counts": mon.get("counts", {}),
            "dispatch": False,
        },
        flow=a.visible(flow, policy["release"], now),
        last_offer=offer,
        publication=False,
        project_drafts="Per altri progetti usa read_design e save_design con repository=lucamarchiol/nome anche se il pilota non è disponibile. Creazione privata con SPEC.md: save_design new_repository=true, poi conferma Desktop esatta e confirmed_revision.",
        authorization="Solo nuove specifiche dopo il passaggio, planning approvato e consenso sviluppo separato. plan_tasks richiede verification del progetto. Risultato: candidato privato, niente push o merge del prodotto.",
    )
    data["wakeAgent"] = (
        data["stale"]
        or bool(data.get("errors"))
        or data["flow"]["stage"]
        in ("technical_hold", "rejected", "reconcile", "unverified", "owner_required")
    )
    return data


def submit_feature(title: str, acceptance: str):
    """Ingresso diretto pilota ritirato. Usare specifica approvata e plan_tasks con il comando di verifica del progetto."""
    return {
        "started": False,
        "mode": "cf2",
        "status": "plan_required",
        "next": "read_design e plan_tasks; nessun consenso implicito",
    }


def tasks():
    """Card native 2.0. La board storica e i suoi blocchi non sono incarichi CF2."""
    state = status()["flow"]
    return [
        {
            "id": tid,
            "stage": state["stage"] if tid == state.get("id") else "blocked",
            "board": a.BOARD,
        }
        for tid in state.get("cards", [])
    ]


def await_feature(task_id: str):
    """Leggi riscontro CF2 per card. L’assenza di prove non vale completamento."""
    a.require(re.fullmatch("t_[a-f0-9]{8}", task_id), "task id")
    state = status()["flow"]
    if task_id != state.get("id"):
        return {
            "id": task_id,
            "pending": False,
            "stage": "blocked" if task_id in state.get("cards", []) else "unverified",
        }
    return dict(state, pending=state["stage"] in ("coder", "running", "ci", "reviewer"))


def serve(role, fc):
    from mcp.server.mcpserver import MCPServer

    a.require(role in ("coder", "reviewer", "orchestrator-assistant"), "role")
    server = MCPServer("factory")
    server.tool()(status)
    server.tool()(fc.catalog_for(role))
    if role != "orchestrator-assistant":
        server.tool()(tasks)
    server.run()


def main():
    if sys.argv[1] == "monitor":
        runpy.run_path(str(a.ROOT / "tools/factory_control.py"), run_name="__main__")
        return
    fc = a.load("factory_control")
    fc.init()
    if sys.argv[1] == "status":
        print(json.dumps(status()))
    else:
        serve(sys.argv[1], fc)
