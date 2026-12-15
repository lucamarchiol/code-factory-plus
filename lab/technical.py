"""Scope-limited handoff: only the Architect may propose an additive erratum."""

import hashlib
import json

from cf2 import space, worker
from cf2.worker import require

from . import intake


def clarify(root, repo, pipe, head, run):
    d = repo.dir
    out = d / ("advice-" + head)
    result = d / ("architect-" + head + ".json")
    require(not out.exists() and not result.exists(), "already proposed")
    ci = json.loads((d / ("ci-" + head + ".json")).read_bytes())
    code = json.loads((d / f"receipt-{run}.json").read_bytes())
    require(
        ci["sha"] == head == code["head"]
        and code["role"] == "coder"
        and ci["status"] == 1,
        "cause",
    )
    repo.load(pipe, head)
    prompt = (
        "Architect Auto: risolvi esclusivamente la contraddizione tecnica segnalata dal Coder sotto, a requisito invariato. Verifica sui file e con una prova indipendente. Se basta correggere un esempio senza cambiare requisiti, aggiungi SOLO codefactorydata/errata.md con motivazione, esempio corretto e riferimento al brief che resta immutato. Nessun altro file o Git. Se cambia il prodotto fermati. Dati: "
        + code["summary"]
        + "\nCI "
        + ci["output"]
    )
    response = worker.turn(pipe, "software-architect", prompt, root / "homes")
    with result.open("x") as x:
        json.dump(dict(response, head=head), x)
    status, data = pipe.send("save")
    require(status == 0, "snapshot")
    space.unpack(data, out)
    extra = "codefactorydata/errata.md"
    prior = set(repo.git("ls-tree", "-r", "--name-only", head).splitlines())
    require(
        extra not in prior
        and prior | {extra}
        == {str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()},
        "scope",
    )
    for path in prior:
        require(
            (out / path).read_bytes() == repo.git("show", head + ":" + path, raw=True),
            "changed",
        )
    return {
        "session": response["session"],
        "digest": intake.digest(out),
        "note": (out / extra).read_text()[:1000],
    }


def apply(repo, head, digest):
    out = repo.dir / ("advice-" + head)
    proof = json.loads((repo.dir / ("architect-" + head + ".json")).read_bytes())
    require(
        proof["head"] == head
        and proof["role"] == "software-architect"
        and intake.digest(out) == digest,
        "decision",
    )
    path = "codefactorydata/errata.md"
    data = (out / path).read_bytes()
    require(1 <= len(data) <= 8192, "note")
    oid = repo.record(
        out,
        "refs/heads/cf/42",
        head,
        "Architect: technical erratum",
        note=hashlib.sha256(data).hexdigest(),
    )
    require(repo.git("diff", "--name-only", head, oid) == path, "scope")
    return oid
