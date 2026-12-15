"""Unprivileged entry: explicit single calls only. No queue, timer, live DB or remote."""

import fcntl
import json
import os
import sys
from pathlib import Path

ROOT = Path("/srv/code-factory-plus/lab/cf2-20261215")
if (
    os.getuid() != 1003
    or Path(__file__).resolve() != ROOT / "runtime/lab/entry.py"
    or not sys.flags.isolated
):
    raise SystemExit("target")
os.umask(0o077)
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "runtime"))
from cf2 import space, worker


def main():
    fd, op, *args = sys.argv[1:]
    pipe = space.Pipe(int(fd))
    from lab.board import invoke

    if op == "worker":
        return invoke(ROOT, pipe, fd, op, *args)
    with (ROOT / "guard.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if op == "exercise":
            from lab.release import exercise

            return exercise(ROOT, pipe, *args)
        if op == "answer":
            from lab.projection import answer

            return answer(ROOT, pipe, *args)
        if op == "probe":
            return worker.turn(pipe, args[0], "", ROOT / "homes", probe=True)
        return invoke(ROOT, pipe, fd, op, *args)


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
