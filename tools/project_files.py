"""Run an in-memory project snapshot in the existing disposable sandbox."""

import json
import re
import subprocess
import sys
from pathlib import PurePosixPath

sys.path.append("/srv/code-factory-plus/source/tools")
import check
import serial_coder as c


def validate(files):
    if (
        type(files) != dict
        or not 1 <= len(files) <= 250
        or len(json.dumps(files)) > 1500000
    ):
        raise ValueError("size")
    seen = set()
    for name, value in files.items():
        if not (
            isinstance(name, str)
            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.\-/]{0,199}", name)
            and all(not x.startswith(".") for x in name.split("/"))
            and check.allowed("coder", name, None)
            and name.casefold() not in seen
            and type(value) == str
            and "\x00" not in value
        ):
            raise ValueError("denied path or content")
        seen.add(name.casefold())
    if any(
        str(p).casefold() in seen for path in files for p in PurePosixPath(path).parents
    ):
        raise ValueError("path collision")
    return files


def run_tests(files, combined=False):
    validate(files)
    script = """import io,json,os,sys,unittest,pathlib
assert os.geteuid()==65534 and set(os.listdir('/sys/class/net'))=={'lo'} and not os.access('/',os.W_OK)
assert not any(os.path.exists(p) for p in ['/var/run/docker.sock','/home/codefactory','/home/hermes','/srv/code-factory-plus'])
for name,body in json.load(sys.stdin).items():
 p=pathlib.Path(name);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as out:out.write(body)
sys.path.insert(0,'/tmp');sys.path.insert(1,'/tmp/src')
suite=unittest.defaultTestLoader.discover('tests' if os.path.isdir('tests') else '.')
r=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
print(json.dumps(dict(total=r.testsRun,failed=len(r.errors)+len(r.failures),skipped=len(r.skipped),errors=[msg[-180:] for _,msg in (r.failures+r.errors)[:3]])))"""
    if combined:
        script = script.replace(";sys.path.insert(1,'/tmp/src')", "").replace(
            "unittest.defaultTestLoader.discover('tests' if os.path.isdir('tests') else '.')",
            "unittest.defaultTestLoader.loadTestsFromName('test_normalize')",
        )
    cmd = [
        "/usr/bin/docker",
        "run",
        "--rm",
        "--pull=never",
        "-i",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--memory=128m",
        "--pids-limit=24",
        "--cpus=0.5",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=4m,mode=1777",
        "-w",
        "/tmp",
        c.IMAGE,
        "timeout",
        "15",
        "python",
        "-I",
        "-B",
        "-c",
        script,
    ]
    proc = subprocess.run(
        cmd, input=json.dumps(files), capture_output=True, timeout=30, text=True
    )
    if proc.returncode or len(proc.stdout) > 8192:
        raise ValueError("sandbox failed")
    result = json.loads(proc.stdout)
    if not result["total"] or result["skipped"]:
        raise ValueError("empty or skipped tests")
    return result
