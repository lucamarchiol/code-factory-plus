"""Unprivileged service process. Only the operator's fixed broker supplies a sandbox."""

import os
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    from cf2 import space, worker
    from live import admission as a
    from live import engine

    a.require(
        os.getuid() == 1003
        and socket.gethostname().split(".")[0] == "hermes-100"
        and sys.flags.isolated
        and ROOT.stat().st_uid == 0,
        "target",
    )
    os.umask(0o077)
    cut = a.policy()
    a.require(
        cut["release"] == ROOT.name
        and a.WORK.resolve() == a.WORK
        and a.WORK.stat().st_uid == 1003
        and not a.WORK.stat().st_mode & 0o077,
        "state",
    )
    op = sys.argv[1]
    fd = int(sys.argv[2]) if len(sys.argv) > 2 else None
    if op == "worker":
        engine.run_worker(space.Pipe(fd), int(sys.argv[3]))
        return 0
    if op == "doctor":
        import json

        result = worker.turn(
            space.Pipe(fd), "coder", "", a.WORK / "sessions", probe=True
        )
        print(json.dumps(result))
        return 0
    if op == "check":
        for role in worker.ROLES:
            worker.catalog(role)
        a.require(
            a.response(cut) is None and not engine.ACTIVE.exists(), "work present"
        )
        k, _disp, db = engine.board()
        a.require(not k.list_tasks(db, include_archived=True), "board not empty")
        db.close()
        print("CF2: fresh gate, roles validated, native board empty, no dispatch")
        return 0
    a.require(op == "tick", "unknown operation")
    try:
        return engine.tick(cut, fd)
    except Exception as exc:  # noqa: BLE001 - never log raw provider errors
        engine.emit(cut, "technical_hold", reason=type(exc).__name__)
        print("CF2: " + type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
