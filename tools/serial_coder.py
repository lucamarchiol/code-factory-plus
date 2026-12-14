"""One explicitly admitted pilot task. Run as administrator, never from chat or cron."""

import ast, fcntl, hashlib, json, os, re, socket, subprocess, sys, time
from pathlib import Path

BASE = "9fa521047f4b514ed781c93d1ba14783011dbcaf"
ID = "t_cfef80f1"
BRANCH = "cf/pilot-first-word"
PROJECT = "p_8fca4e4f"
LAB = "/srv/code-factory-plus/lab"
REPO = LAB + "/pilot"
WT = REPO + "/.worktrees/" + ID
HP = "/home/codefactory/.hermes/installs/274bc22fb89c6d39/environments/3e7e246df6244667a7c27f99e221ce6b/venv/bin/python"
IMAGE = "sha256:b47659d21a60135f52f162f9a9234784dcef99bdbaf6cd57c8486bfd0eddb29d"
A = "normalize.py"
B = "test_normalize.py"
RECEIPT = Path("/srv/code-factory-plus/admin/serial-first-word")


class Denied(Exception):
    pass


def check(ok, msg):
    if not ok:
        raise Denied(msg)


def admit(d, base, now):
    check(
        d["project"] == PROJECT
        and d["board"] == "cf-pilot"
        and not d["errors"]
        and not d["expired"]
        and not d["wakeAgent"]
        and 0 <= now - d["at"] < 720
        and d["quota"]["action"] == "normal"
        and d["github"]["ok"]
        and d["github"]["dev"] == base
        and not d["github"]["prs"],
        "admission",
    )


def parse(raw):
    check(len(raw) < 6000, "size")
    d = json.loads(raw)
    check(
        isinstance(d, dict)
        and set(d) == {"code", "tests"}
        and all(isinstance(s, str) for s in d.values()),
        "schema",
    )
    for key, src in d.items():
        tree = ast.parse(src)
        kind = ast.FunctionDef if key == "code" else ast.ClassDef
        check(
            len(tree.body) == 1
            and isinstance(tree.body[0], kind)
            and tree.body[0].name
            == ("first_word" if key == "code" else "TestFirstWord"),
            "target",
        )
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                check(
                    key == "tests"
                    and n.module == "normalize"
                    and not n.level
                    and len(n.names) == 1
                    and n.names[0].name == "first_word"
                    and not n.names[0].asname,
                    "import",
                )
            if isinstance(n, ast.Attribute):
                check(n.attr in ("split", "assertEqual", "TestCase"), "attribute")
            if isinstance(n, ast.Call):
                check(
                    isinstance(n.func, ast.Attribute)
                    or isinstance(n.func, ast.Name)
                    and n.func.id == "first_word"
                    and key == "tests",
                    "call",
                )
            if isinstance(n, ast.Name):
                check(not n.id.startswith("_"), "name")
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                check(not n.decorator_list and not n.name.startswith("_"), "decorator")
            check(
                not isinstance(
                    n,
                    (
                        ast.Import,
                        ast.Global,
                        ast.Nonlocal,
                        ast.AsyncFunctionDef,
                        ast.While,
                        ast.Lambda,
                        ast.Delete,
                        ast.Raise,
                        ast.With,
                        ast.Try,
                    ),
                ),
                "syntax",
            )
    return d


def user(cmd, data="", timeout=35):
    p = subprocess.run(
        [
            "/usr/sbin/runuser",
            "-u",
            "codefactory",
            "--",
            "/usr/bin/env",
            "-i",
            "PATH=/usr/bin:/bin",
            "HOME=/home/codefactory",
            "HERMES_HOME=/home/codefactory/.hermes",
            "TMPDIR=" + LAB,
            *cmd,
        ],
        text=True,
        input=data,
        capture_output=True,
        timeout=timeout,
        cwd="/",
    )
    if p.returncode:
        raise Denied(
            "child failed "
            + str(p.returncode)
            + " "
            + str(re.findall(r"[A-Za-z]+Error", p.stderr)[-2:])
        )
    return p.stdout.strip("\n")


def git(*args, root=WT):
    return user(["/usr/bin/git", "-C", root, "-c", "core.hooksPath=/dev/null", *args])


BOARD = """from hermes_cli import kanban_db as k
from hermes_cli.kanban_db_connect import connect
from hermes_cli.kanban_db_dispatch import dispatch_profile_allowlist_summary
assert dispatch_profile_allowlist_summary().startswith('none')
c=connect(board='cf-pilot');tid='t_cfef80f1';t=k.get_task(c,tid);assert t.project_id=='p_8fca4e4f' and t.assignee=='coder' and t.branch_name=='cf/pilot-first-word' and t.workspace_path=='/srv/code-factory-plus/lab/pilot/.worktrees/'+tid and t.completion_contract=='lucamarchiol/code-factory-plus-pilot'
"""


def board(code):
    return user([HP, "-I", "-B", "-c", BOARD + code])


SANDBOX = r"""import os,sys,json,unittest,io
assert os.geteuid()==65534 and not any(os.path.exists(p) for p in ['/var/run/docker.sock','/home/codefactory','/home/hermes','/srv/code-factory-plus'])
assert set(os.listdir('/sys/class/net'))=={'lo'} and not os.access('/',os.W_OK)
d=json.load(sys.stdin)
for name in ['normalize.py','test_normalize.py']:open(name,'x').write(d[name])
sys.path.insert(0,'/tmp');import test_normalize,normalize
r=unittest.TextTestRunner(stream=io.StringIO()).run(unittest.defaultTestLoader.loadTestsFromModule(test_normalize));errors=r.errors+r.failures
if d['stage']=='green':
 for x,y in [('', ''),(' \t\r',''),('  a\u00a0b','a'),('!x,  y','!x,'),('一\u3000二','一'),('solo','solo')]:assert normalize.first_word(x)==y
print(json.dumps([r.testsRun,len(errors),all(t.id().startswith('test_normalize.TestFirstWord.') and 'first_word' in msg for t,msg in errors)]))"""


def test(files, stage):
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
        IMAGE,
        "timeout",
        "15",
        "python",
        "-I",
        "-B",
        "-c",
        SANDBOX,
    ]
    p = subprocess.run(
        cmd,
        input=json.dumps(dict(files, stage=stage)),
        text=True,
        capture_output=True,
        timeout=30,
    )
    check(p.returncode == 0, "sandbox " + stage)
    n, bad, expected = json.loads(p.stdout)
    print(stage, n, bad, flush=True)
    check(
        (stage == "base" and n == 8 and not bad)
        or (stage == "red" and n >= 13 and bad == n - 8 and expected)
        or (stage == "green" and n >= 13 and not bad),
        "test " + stage,
    )
    return n


def writefile(name, text):
    check(name in (A, B), "path")
    user(
        [
            HP,
            "-I",
            "-B",
            "-c",
            "import os,sys,stat;fd=os.open(sys.argv[1],os.O_WRONLY|os.O_NOFOLLOW);s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_nlink==1;os.ftruncate(fd,0);os.write(fd,sys.stdin.buffer.read());os.close(fd)",
            WT + "/" + name,
        ],
        text,
    )


def run():
    check(
        os.geteuid() == 0
        and socket.gethostname().split(".")[0] == "hermes-100"
        and sys.flags.isolated
        and __debug__,
        "host",
    )
    os.umask(0o077)
    lock = (RECEIPT.parent / "serial.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    check(
        git("rev-parse", "dev", root=REPO) == BASE
        and not git("status", "--porcelain", root=REPO),
        "checkout",
    )
    admit(
        json.loads(
            user([HP, "-I", "-B", "/opt/cf-pilot/factory_control.py", "status"])
        ),
        BASE,
        time.time(),
    )
    check(not RECEIPT.exists(), "already attempted")
    files = {name: git("show", BASE + ":" + name, root=REPO) + "\n" for name in (A, B)}
    for name, oid in [
        (A, "1c0a9945e8e37f64f8004cb390fd2f20c697a238"),
        (B, "8198b75b9ac48b236ae62577752a768d5c45c041"),
    ]:
        b = files[name].encode()
        check(
            hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
            == oid,
            "base file",
        )
    test(files, "base")
    RECEIPT.mkdir()
    rid = int(
        board(
            "assert t.status=='blocked' and not any(x.status in ('running','ready','review') for x in k.list_tasks(c));assert k.unblock_task(c,tid);a=k.claim_task(c,tid,ttl_seconds=480,expect_assignee='coder',claimer='cf-serial');assert a;print(a.current_run_id)"
        )
    )
    try:
        git("worktree", "add", "-b", BRANCH, WT, BASE, root=REPO)
        check(
            git("rev-parse", "HEAD") == BASE
            and git("branch", "--show-current") == BRANCH,
            "worktree",
        )
        prompt = "Pilota first_word. Solo JSON valido senza markdown con due stringhe code e tests, codice Python da appendere. code: solo def first_word(text): usa parts = text.split() e ritorna la prima parola oppure stringa vuota. Nessuna annotazione, decoratore o import. tests: una classe TestFirstWord(unittest.TestCase) con cinque metodi test_ distinti per stringa vuota, soli spazi, Unicode, punteggiatura e parola singola. Ogni metodo inizia con from normalize import first_word e usa self.assertEqual. unittest già importato. Niente altro."
        raw = user(
            [
                "/usr/bin/timeout",
                "100",
                HP,
                "-I",
                "-B",
                "/srv/code-factory-plus/adapter/pilot_turn.py",
                "coder",
                prompt,
            ],
            timeout=110,
        )
        check(
            raw.startswith(
                "coder openai-codex gpt-6.3-astra medium codex_responses 0\n"
            ),
            "model",
        )
        raw = raw.split("\n", 1)[1]
        (RECEIPT / "proposal.json").write_text(raw)
        d = parse(raw)
        for stage, name, key in [("red", B, "tests"), ("green", A, "code")]:
            files[name] += "\n\n" + d[key].strip() + "\n"
            n = test(files, stage)
            writefile(name, files[name])
            git("add", "--", name)
            git("diff", "--cached", "--check")
            git("commit", "-m", stage + ": first_word Unicode", "--", name)
            check(git("show", "HEAD:" + name) + "\n" == files[name], "tree mismatch")
            print(stage, git("rev-parse", "HEAD"), flush=True)
        head = git("rev-parse", "HEAD")
        check(
            re.fullmatch("[a-f0-9]{40}", head) and not git("status", "--porcelain"),
            "dirty",
        )
        print(
            user(
                [
                    "/usr/bin/python3",
                    "-I",
                    "-B",
                    "/srv/code-factory-plus/source/tools/check.py",
                    "changes",
                    "coder",
                    WT,
                    BASE,
                    head,
                ]
            )
        )
        (RECEIPT / "candidate.json").write_text(
            json.dumps(dict(task=ID, base=BASE, head=head, tests=n, branch=BRANCH))
        )
        board(
            f"assert k.block_task(c,tid,reason='GREEN locale {n} test, {head}. Attesa pubblicazione Delivery, non rilanciare.',expected_run_id={rid})"
        )
    finally:
        board(
            f"if t.current_run_id=={rid}:assert k.block_task(c,tid,reason='Riconciliare esecuzione seriale, non ripetere automaticamente',expected_run_id={rid})"
        )


if __name__ == "__main__":
    run()
