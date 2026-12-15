"""Send from the verified operator checkout, never run a worker-owned file as root.
The Docker process only receives a socket, the fixed image and the in-container transport.
"""

import os
import socket
import subprocess as sp
import uuid


def run(root, python, image, server, args):
    if (
        socket.gethostname().split(".")[0] != "hermes-100"
        or os.getuid() != 0
        or root != "/srv/code-factory-plus/lab/cf2-20261215"
    ):
        raise SystemExit("target")
    user, child = socket.socketpair()
    name = "cf2-" + uuid.uuid4().hex
    docker = [
        "/usr/bin/docker",
        "run",
        "--rm",
        "--pull=never",
        "--name",
        name,
        "--label",
        "cf2.lab=isolated",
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
        image,
        "-I",
        "-B",
        "-u",
        "-c",
        server,
    ]
    proc = sp.Popen(docker, stdin=child, stdout=child)
    child.close()
    try:
        command = [
            "/usr/sbin/runuser",
            "-u",
            "codefactory",
            "--",
            "/usr/bin/env",
            "-i",
            "PATH=/usr/bin:/bin",
            "HOME=/home/codefactory",
            "HERMES_HOME=/home/codefactory/.hermes",
            "TMPDIR=" + root + "/homes",
            python,
            "-I",
            "-B",
            root + "/runtime/lab/entry.py",
            str(user.fileno()),
            *args,
        ]
        return sp.run(
            command,
            pass_fds=(user.fileno(),),
            stdin=sp.DEVNULL,
            timeout=275,
            check=False,
        ).returncode
    finally:
        user.close()
        try:
            proc.wait(timeout=6)
        except sp.TimeoutExpired:
            sp.run(
                ["/usr/bin/docker", "stop", "-t", "1", name],
                timeout=12,
                check=True,
                stdout=sp.DEVNULL,
            )
            proc.wait(timeout=5)
