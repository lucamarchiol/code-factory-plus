"""One-off integration test on disposable inputs. Not shipped in the live payload."""

import json
import os
import subprocess as sp
import sys
from pathlib import Path
from unittest.mock import patch

BASE = Path("/srv/code-factory-plus/lab/cf2-20261215")
R = BASE / "test-live-engine"
if (
    os.getuid() != 1003
    or Path(__file__).resolve() != BASE / "runtime/checks/isolated_tick.py"
    or R.resolve() != R
    or not sys.flags.isolated
):
    raise SystemExit("target")
sys.path.insert(0, str(BASE / "runtime"))
from cf2.space import Pipe
from live import admission as a
from live import engine as e

os.umask(0o077)
e.WORK = a.WORK = R
e.ACTIVE = R / "active.json"
e.RESULT = R / "status.json"
e.SRC = R / "seed"
e.WORKER_ENTRY = Path(__file__).resolve()
a.pp.ROOT = R / "documents"
if sys.argv[1] == "worker":
    e.run_worker(Pipe(int(sys.argv[2])), int(sys.argv[3]))
    raise SystemExit(0)
fd = int(sys.argv[1])
phase = sys.argv[2]
cut = {"release": "isolated-tick", "orchestrator": 100, "architect": 100}
if phase == "seed":
    R.mkdir()
    for sub in ("sessions", "jobs", "seed", "native", "offers"):
        (R / sub).mkdir()
    src = e.SRC
    (src / "README.md").write_text(
        "Small offline word metric tool. Preserve this document.\n"
    )
    (src / ".github").mkdir()
    (src / ".github/policy").write_text("preserve me\n")

    def git(*args):
        return sp.check_output(["git", *args], cwd=src).decode().strip()

    git("init", "-q", "-b", "dev")
    git("add", ".")
    git(
        "-c",
        "user.name=CF2",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "base",
    )
    base = git("rev-parse", "HEAD")
    rev = a.pp.draft(
        a.pp.ROOT,
        base,
        "Isolated CLI acceptance",
        "Create count.js in Node: accept UTF-8 text on stdin. Write the number of whitespace-separated words and a newline; empty input is zero. Include automated tests exercising the CLI, no extra dependencies.",
        "Preserve README.md and controls. Tests via node --test. No GitHub.",
    )
    design = a.pp.read(a.pp.ROOT, rev, base)
    contract = a.contract(
        design,
        101,
        [
            {
                "title": "Count words",
                "acceptance": "Blank, Unicode, multiple whitespace, final line, tests. Use only the workspace tool.",
                "parents": [],
            }
        ],
        "node --test",
    )
    pin = a.digest(contract)
    a.pp.persist(R / "offers", pin + ".json", a.pp.encode(contract))
    a.store(R / "fixture.json", {"base": base, "pin": pin, "rev": rev})
fixture = a.read(R / "fixture.json")
reply = (fixture["rev"], fixture["pin"], 102)
with (
    patch.object(
        a,
        "monitor",
        return_value={
            "github": {"dev": fixture["base"]},
            "quota": {"action": "normal"},
        },
    ),
    patch.object(a, "response", return_value=reply),
    patch.object(a.pp, "receipt", return_value=101),
):
    if phase != "seed":
        a.require(a.read(e.ACTIVE)["stage"] == phase, "unexpected state")
    a.require(e.tick(cut, fd) == 0, "tick")
    print(json.dumps(a.read(e.RESULT)))
