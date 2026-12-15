"""Mac-side one-shot lab client. Only for a separately authorized operator session."""

import argparse
import shlex
import subprocess as sp
from pathlib import Path

HOST = "hermes.lucamarchiol.eu"
ROOT = "/srv/code-factory-plus/lab/cf2-20261215"
PYTHON = "/home/codefactory/.hermes/installs/274bc22fb89c6d39/environments/3e7e246df6244667a7c27f99e221ce6b/venv/bin/python"
IMAGE = "sha256:1507cbfc550a63a6b7396791ca4f00df17beb56342d2447b3f106c306f525579"
KEY = "SHA256:wZDqM7ersg4d591b9Tng4qbbih+au1Mm5HQrakfKxLg"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        choices=[
            "probe",
            "design",
            "plan",
            "init",
            "start",
            "resume",
            "build",
            "ci",
            "gate",
            "review",
            "retry-review",
            "decide",
            "fix",
            "refer-tech",
            "clarify-tech",
            "apply-tech",
            "integrate-local",
            "close-local",
            "attest",
            "simulate",
            "status",
            "exercise",
            "project-view",
            "answer",
        ],
    )
    p.add_argument("params", nargs="+")
    args = p.parse_args()
    lab = Path(__file__).resolve().parent
    if KEY not in sp.check_output(["ssh-keygen", "-F", HOST, "-l"], text=True).split():
        raise SystemExit("host key not recognized")
    # No remote file is evaluated by the privileged parent. Drop identity before importing Hermes.
    source = (lab / "transport.py").read_text() + "\nimport sys\n"
    server = (lab.parent / "cf2/sandbox.py").read_text()
    source += (
        "sys.exit(run("
        + ",".join(
            map(repr, (ROOT, PYTHON, IMAGE, server, [args.action, *args.params]))
        )
        + "))"
    )
    remote = (
        'set -eu; test "$(hostname -s)" = hermes-100; test "$(id -u)" = 0; test "$(id -u codefactory)" = 1003; test "$(realpath '
        + ROOT
        + ')" = '
        + ROOT
        + "; exec /usr/bin/python3 -I -B -c "
        + shlex.quote(source)
    )
    return sp.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "UpdateHostKeys=no",
            "-o",
            "ForwardAgent=no",
            "-o",
            "HostKeyAlgorithms=ssh-ed25519",
            "-o",
            "ConnectTimeout=10",
            "root@" + HOST,
            remote,
        ],
        timeout=300,
        check=False,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
