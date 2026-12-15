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


def design_adapter(name, original):
    pp = a.pp
    folder = a.WORK / "project-drafts"

    def target(repo):
        a.require(
            re.fullmatch(r"lucamarchiol/[A-Za-z0-9_.-]{1,100}", repo)
            and repo.split("/")[1] not in (".", "..")
            and not repo.lower().endswith(".git"),
            "repository",
        )
        return repo.lower()

    def save_design(
        title: str = "",
        spec: str = "",
        instructions: str = "",
        repository: str = "",
        new_repository: bool = False,
        confirmed_revision: str = "",
    ):
        """Per progetti diversi dal pilota usa repository=lucamarchiol/nome, anche se il monitor pilota è indisponibile. Solo su richiesta esplicita di creazione usa new_repository=true. Mostra la frase confirmation esatta. Solo dopo risposta umana identica richiama save_design con repository, new_repository=true e confirmed_revision, senza ripetere i testi. Crea privato e carica solo SPEC.md. Nessun avvio lavori."""
        from . import private_create as creator

        if confirmed_revision:
            a.require(
                new_repository and not (title or spec or instructions), "creation only"
            )
            repo = target(repository)
            creator.validate(repo, confirmed_revision)
            row = read_design(confirmed_revision, repo)
            a.require(row["new_repository"] is True, "not a creation request")
            return creator.request("cf-create", repo, confirmed_revision)
        if not repository and not new_repository:
            return original(title, spec, instructions)
        repo = target(repository)
        a.require(not new_repository or repo != pp.REPO.lower(), "pilot")
        row = dict(
            repository=repo,
            new_repository=new_repository,
            title=pp.text(title, 5, 120),
            spec=pp.text(spec, 100, 32000),
            instructions=pp.text(instructions, 20, 12000),
        )
        rev = a.digest(row)
        confirmation = creator.phrase(repo, rev) if new_repository else None
        pp.persist(folder, rev + ".json", pp.encode(row))
        return dict(
            repository=repo,
            revision=rev,
            created=False,
            published=False,
            state="confirmation_required" if new_repository else "unbound_draft",
            confirmation=confirmation,
            approved_for_plan=False,
        )

    def read_design(revision: str = "", repository: str = ""):
        """Per bozze indipendenti indica repository=lucamarchiol/nome o la revisione esatta. Senza argomenti: solo pilota."""
        repo = target(repository) if repository else ""
        if revision:
            a.require(re.fullmatch("[a-f0-9]{64}", revision), "revision")
            path = folder / (revision + ".json")
            if path.exists():
                row = a.read(path)
                a.require(
                    a.digest(row) == revision
                    and (not repo or row["repository"] == repo),
                    "draft",
                )
                return dict(row, revision=revision, approved_for_plan=False)
            a.require(not repo, "unknown revision")
        if not repo:
            return original(revision)
        rows = []
        for path in sorted(
            folder.glob("*.json"), key=lambda p: p.lstat().st_mtime, reverse=True
        ):
            row = read_design(path.stem)
            if row["repository"] == repo:
                rows.append(
                    {
                        k: row[k]
                        for k in (
                            "title",
                            "revision",
                            "repository",
                            "approved_for_plan",
                        )
                    }
                )
                if len(rows) == 20:
                    break
        return rows

    return {"save_design": save_design, "read_design": read_design}[name]


def serve(role, fc):
    from mcp.server.mcpserver import MCPServer

    a.require(role in fc.ROLES, "role")
    server = MCPServer("factory")
    server.tool()(status)
    server.tool()(fc.catalog_for(role))
    if role != "orchestrator-assistant":
        server.tool()(tasks)
    if role == "orchestrator":
        server.tool()(submit_feature)
        server.tool()(await_feature)
        server.tool()(a.plan_tasks)
    if role in ("software-architect", "orchestrator"):

        class Designs:
            @staticmethod
            def tool():
                def only(fn):
                    if fn.__name__ in ("read_design", "save_design"):
                        server.tool()(design_adapter(fn.__name__, fn))
                    return fn

                return only

        a.pp.register(Designs(), role, None, status)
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
