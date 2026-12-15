"""Exercise the two existing planning roles. Inputs/outputs are inert until explicitly pinned in lab."""

import hashlib
import json

from cf2 import space, worker
from cf2.worker import require


def digest(root):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        require(not p.is_symlink(), "link")
        if p.is_file():
            h.update(
                str(p.relative_to(root)).encode()
                + b"\0"
                + hashlib.sha256(p.read_bytes()).digest()
            )
    return h.hexdigest()


def prepare(root, pipe, op, source, key, args):
    d = root / "evidence" / key
    request = (source / "request.md").read_text()
    require(not (root / key).exists(), "duplicate project")
    if op == "design":
        d.mkdir()
        role = "software-architect"
        prompt = "Auto, incarico di collaudo isolato, nessuna pubblicazione. Verifica gli strumenti disponibili con workspace_terminal, decidi la tecnica, senza implementare. Scrivi in /work esattamente due file: base/codefactorydata/brief.md (contratto completo, motivazioni, comandi verificabili, criteri, struttura e limiti) e ci.sh (solo comando riproducibile di test per la CI isolata, senza rete, deve fallire se mancano i test). Non usare Git.\n"
    else:
        require(
            op == "plan" and args == ("lab-only", digest(d / "design")),
            "specific revision required",
        )
        require(not (d / "plan").exists(), "existing plan")
        role = "orchestrator"
        require(pipe.send("load", space.pack(d / "design"))[0] == 0, "design")
        prompt = "In laboratorio, sola pianificazione sulla revisione fornita. Leggi base/codefactorydata/brief.md e ci.sh da workspace_terminal. Non modificare la decisione tecnica. Organizza una unità verificabile issue 42 sul ramo cf/42 per dev, dipendente dalla disponibilità della base. Scrivi in /work solo issue.md con il mandato e i criteri, build.md con la consegna operativa al Coder che userà il contenuto di base/ come root, senza lo script ci.sh esterno. Niente git, pubblicazione o gestione credenziali. Non chiedere approvazioni: il risultato è una bozza per il test.\n"
    out = worker.turn(pipe, role, prompt + request, root / "homes")
    with (d / (op + ".json")).open("x") as x:
        json.dump(out, x)
    code, data = pipe.send("save")
    require(code == 0, "result")
    target = d / op
    space.unpack(data, target)
    paths = {"base/codefactorydata/brief.md", "ci.sh"}
    if op == "plan":
        for p in paths:
            require(
                (target / p).read_bytes() == (d / "design" / p).read_bytes(),
                "decision changed",
            )
        paths.update(("issue.md", "build.md"))
    require(
        {str(p.relative_to(target)) for p in target.rglob("*") if p.is_file()} == paths,
        "files",
    )
    if op == "plan":
        (target / "branch").write_text("dev\n")
    return {
        "session": out["session"],
        "role": role,
        "calls": len(out["calls"]),
        "digest": digest(target),
        "summary": out["summary"][:500],
        "ci": (target / "ci.sh").read_text()[:350],
    }
