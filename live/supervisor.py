"""Root-owned fixed container broker, called by the existing oneshot service only.
No external command, file path, image, mount or role is accepted from a worker.
"""

import fcntl
import os
import pwd
import socket
import subprocess as sp
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = "/home/codefactory/.hermes/installs/274bc22fb89c6d39/environments/3e7e246df6244667a7c27f99e221ce6b/venv/bin/python"
IMAGE = "sha256:1507cbfc550a63a6b7396791ca4f00df17beb56342d2447b3f106c306f525579"
HOME = "/home/codefactory"


def invoke(op, fd=None):
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": HOME,
        "USER": "codefactory",
        "LOGNAME": "codefactory",
        "HERMES_HOME": HOME + "/.hermes",
        "TMPDIR": HOME + "/.hermes/cf2/sessions",
    }
    args = [PYTHON, "-I", "-B", str(ROOT / "live/entry.py"), op]
    if fd is not None:
        args.append(str(fd))
    return sp.run(
        args,
        stdin=sp.DEVNULL,
        pass_fds=() if fd is None else (fd,),
        timeout=285,
        cwd=ROOT,
        env=env,
        user=1003,
        group=1003,
        extra_groups=(),
        umask=0o077,
        check=False,
    ).returncode


def sandbox(op):
    name = "cf2-live-" + uuid.uuid4().hex
    parent, child = socket.socketpair()
    cmd = [
        "/usr/bin/docker",
        "run",
        "--rm",
        "--pull=never",
        "--name",
        name,
        "--label",
        "cf2.runtime=native",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=128",
        "--memory=768m",
        "--cpus=1",
        "--user=1003:1003",
        "--tmpfs",
        "/work:rw,uid=1003,gid=1003,size=96m",
        "--tmpfs",
        "/tmp:rw,size=192m",
        "--env",
        "HOME=/tmp",
        "--workdir=/work",
        "-i",
        "--entrypoint",
        "python3",
        IMAGE,
        "-I",
        "-B",
        "-u",
        "-c",
        (ROOT / "cf2/sandbox.py").read_text(),
    ]
    p = sp.Popen(cmd, stdin=child, stdout=child)
    child.close()
    try:
        return invoke(op, parent.fileno())
    finally:
        parent.close()
        try:
            p.wait(timeout=6)
        except sp.TimeoutExpired:
            sp.run(
                ["/usr/bin/docker", "stop", "-t", "1", name],
                timeout=15,
                check=True,
                stdout=sp.DEVNULL,
            )
            p.wait(timeout=5)


def main():
    if not (
        os.getuid() == 0
        and sys.flags.isolated
        and socket.gethostname().split(".")[0] == "hermes-100"
        and pwd.getpwnam("codefactory").pw_uid == 1003
        and ROOT.parent == Path("/opt/code-factory-v2/releases")
        and len(sys.argv) == 2
        and sys.argv[1] in ("check", "doctor", "tick")
    ):
        raise SystemExit("target")
    for path in (
        ROOT,
        ROOT.parent,
        ROOT.parent.parent,
        ROOT / "live",
        ROOT / "cf2",
        ROOT / "cf2/sandbox.py",
    ):
        if path.resolve() != path or path.stat().st_uid or path.stat().st_mode & 0o022:
            raise SystemExit("owner")
    op = sys.argv[1]
    with open("/srv/code-factory-plus/admin/serial.lock", "r+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if op == "doctor":
            return sandbox(op)
        status = invoke(op)
        return sandbox(op) if op == "tick" and status == 73 else status


if __name__ == "__main__":
    raise SystemExit(main())
