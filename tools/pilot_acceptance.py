"""Administrative native acceptance probe. Only grant an ephemeral, repo-specific reader."""

import json
import re
import subprocess
import sys

sys.path.insert(0, "/opt/cf-pilot")
from review_gate import APPS, REPO, must, scoped

CHILD = r"""
import sys,os,json,shutil,pathlib
p=pathlib.Path('/home/codefactory/.hermes/profiles/reviewer')
assert p.is_mount() and p.resolve()==p and os.getuid()==1003 and not list(p.iterdir())
assert shutil.which('gh')=='/opt/cf-pilot/gh'
os.umask(0o077)
(p/'config.yaml').write_text('{}')
try:
 with (p/'.env').open('x') as out:out.write('GH_TOKEN='+sys.stdin.readline().strip()+'\n')
 from hermes_cli.kanban_pr_acceptance import collect_acceptance
 r=collect_acceptance(sys.argv[1],sys.argv[2],assignee='reviewer')
 if sys.argv[4]:
  assert r['ok'] and r['head_sha']==sys.argv[3] and r['pr_url']==sys.argv[2] and sorted((x['context'],x['app_id']) for x in r['required'])==[('CF Independent Review',6207103),('cf-pilot-python',15368)]
  from hermes_cli import kanban_db as k
  from hermes_cli.kanban_db_connect import connect
  c=connect(board='cf-pilot');tid=sys.argv[4];t=k.get_task(c,tid)
  assert t.status=='review' and t.assignee=='reviewer' and t.project_id=='p_8fca4e4f' and (t.completion_contract==sys.argv[2] or (sys.argv[5] and t.branch_name==sys.argv[5] and t.completion_contract==sys.argv[1] and t.created_by=='orchestrator' and ((__import__('re').fullmatch('cf-plan-[a-f0-9]{32}-[1-9][0-9]?',t.idempotency_key or '') and t.branch_name=='cf/'+t.idempotency_key and t.body.startswith('Spec: '+t.idempotency_key.split('-')[2])) or (t.body=='CF-PILOT-V1-AUTO' and t.title.startswith('CF-AUTO: ')) or (t.idempotency_key.startswith('cf-feature-') and t.branch_name=='cf/'+t.idempotency_key and t.idempotency_key=='cf-feature-'+__import__('hashlib').sha256((t.title.casefold()+chr(10)+t.body).encode()).hexdigest()[:24]))) or (tid=='t_cfef80f1' and t.completion_contract==sys.argv[1] and t.branch_name=='cf/pilot-first-word' and sys.argv[2].endswith('/pull/5') and sys.argv[3]=='adbdfb187a40da1f330e38d5c5dedb79a4c6f0ea'))
  run=k.claim_review_task(c,tid,ttl_seconds=160,expect_assignee='reviewer',claimer='admin:native-audit');assert run
  try:
   assert k.complete_task(c,tid,result='Contratto nativo PR verificato: '+sys.argv[2]+' SHA '+sys.argv[3],metadata={'published_pr':sys.argv[2]},expected_run_id=run.current_run_id,fire_lifecycle_hook=False)
   assert k.get_task(c,tid).status=='done'
  finally:
   if k.get_task(c,tid).current_run_id==run.current_run_id:k.block_task(c,tid,reason='native audit interrupted',expected_run_id=run.current_run_id)
 print(json.dumps({k:r.get(k) for k in ['ok','classification','required','head_sha','pr_url']}))
finally:(p/'.env').unlink(missing_ok=True)
"""


def audit(number, head, task=None, branch=None):
    if task:
        must(re.fullmatch(r"t_[a-f0-9]{8}", task), "task id")
    must(number > 0 and re.fullmatch("[a-f0-9]{40}", head), "bad target")
    url = f"https://github.com/{REPO}/pull/{number}"
    python = "/home/codefactory/.hermes/installs/274bc22fb89c6d39/environments/3e7e246df6244667a7c27f99e221ce6b/venv/bin/python"
    cmd = [
        "systemd-run",
        "--collect",
        "--quiet",
        "--wait",
        "--pipe",
        "--uid=codefactory",
        "-p",
        "ProtectSystem=strict",
        "-p",
        "PrivateTmp=yes",
        "-p",
        "NoNewPrivileges=yes",
        "-p",
        "RuntimeMaxSec=110",
        "-p",
        "TemporaryFileSystem=/home/codefactory/.hermes/profiles/reviewer:rw,mode=0700,uid=1003,gid=1003",
        "--setenv=HERMES_HOME=/home/codefactory/.hermes",
        "--setenv=HOME=/home/codefactory",
        "--setenv=PATH=/opt/cf-pilot:/usr/bin:/bin",
        "--setenv=GH_NO_UPDATE_NOTIFIER=1",
        python,
        "-I",
        "-B",
        "-c",
        CHILD,
        REPO,
        url,
        head,
        task or "",
        branch or "",
    ]
    if task:
        cmd[1:1] = [
            "-p",
            "ReadWritePaths=/home/codefactory/.hermes/kanban/boards/cf-pilot",
        ]
    with scoped(
        "review",
        dict(contents="read", pull_requests="read", checks="read", statuses="read"),
    ) as token:
        x = subprocess.run(
            cmd, input=token + "\n", capture_output=True, text=True, timeout=120
        )
        if x.returncode:
            print(
                "probe failed",
                x.returncode,
                re.findall(r"([A-Za-z]+Error):?", x.stderr)[-3:],
            )
            raise SystemExit(2)
        r = json.loads(x.stdout)
        must(
            r["ok"]
            and r["pr_url"] == url
            and r["head_sha"] == head
            and sorted((i["context"], i["app_id"]) for i in r["required"])
            == sorted(APPS.items()),
            "acceptance " + str(r["classification"]),
        )
        return r


if __name__ == "__main__":
    must(len(sys.argv) in (3, 4), "arguments")
    print(audit(int(sys.argv[1]), sys.argv[2], *sys.argv[3:]))
