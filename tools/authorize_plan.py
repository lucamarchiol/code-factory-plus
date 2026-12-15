"""Pin a separately authorized development plan. Never exposed as an MCP tool."""

import fcntl, hashlib, json, os, re, socket, sqlite3, sys, time

sys.path.insert(0, "/opt/cf-pilot")
import pilot_flow as f
from review_gate import REPO, RID, must


def digest(x):
    return hashlib.sha256(
        json.dumps(
            x, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def inspect_plan(rev, base):
    must(re.fullmatch("[a-f0-9]{64}", rev), "revision")
    raw = f.board(f"""import project_plan as pp
rev={rev!r};design=pp.read(pp.ROOT,rev,{base!r});plan=json.loads((pp.ROOT/(rev+'.plan')).read_text());assert plan['revision']==rev and pp.receipt(rev)==plan['approval'] and plan['approval'];items=pp.graph(plan['tickets']);ids=[]
for i,ticket in enumerate(items,1):
 key='cf-plan-'+rev[:32]+'-'+str(i);t,=[t for t in k.list_tasks(db,include_archived=True) if t.idempotency_key==key];assert t.title==ticket['title'] and t.body=='Spec: '+rev+chr(10)+ticket['acceptance'] and t.created_by=='orchestrator' and t.status=='blocked' and not t.started_at and not t.current_run_id and t.project_id==fc.PROJECT and t.assignee=='coder' and t.branch_name=='cf/'+key and t.completion_contract==fc.REPO and sorted(k.parent_ids(db,t.id))==sorted(ids[j-1]['id'] for j in ticket['parents']);ids.append(dict(id=t.id,key=key,parents=k.parent_ids(db,t.id),title=t.title,body=t.body))
print(json.dumps(dict(design=design,cards=ids)))""")
    return json.loads(raw)


def package(payload, base):
    return dict(
        **payload,
        revision=digest(payload["design"]),
        base=base,
        repo=REPO,
        rid=RID,
        project="p_8fca4e4f",
        board="cf-pilot",
        branch="dev",
        develop=True,
    )


def pin(data, expected):
    must(digest(data) == expected, "changed plan")
    path = f.ROOT / "development.json"
    must(not path.exists(), "prior mandate")
    temp = path.with_suffix(".next")
    with temp.open("x") as out:
        json.dump(dict(data, expires=int(time.time()) + 86400), out)
        out.flush()
        os.fsync(out.fileno())
    os.link(temp, path)
    temp.unlink()
    try:
        saved = f.multi.mandate(f.ROOT)
        must(
            saved["revision"] == data["revision"] and saved["cards"] == data["cards"],
            "receipt",
        )
    except BaseException:
        path.rename(path.with_suffix(".rejected"))
        raise
    print("pinned", saved["revision"], [a["id"] for a in saved["cards"]])


def ready():
    must(
        os.getuid() == 0
        and __debug__
        and sys.flags.isolated
        and socket.gethostname().split(".")[0] == "hermes-100",
        "host",
    )
    os.umask(0o077)
    lock = (f.ROOT.parent / "serial.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    f.health()
    db = sqlite3.connect("file:" + str(f.ROOT / "flow.db") + "?mode=ro", uri=True)
    rows = [
        json.loads(r[0]) for r in db.execute("select payload from jobs order by rowid")
    ]
    db.close()
    must(
        all(a["stage"] == "done" for a in rows)
        and not f.select()
        and not (f.ROOT / "development.json").exists(),
        "busy",
    )
    last = rows[-1]
    base = last["merge"]
    f.source(dict(base=base, original=last["blobs"]))
    return lock, base


if __name__ == "__main__":
    lock, base = ready()
    data = package(inspect_plan(sys.argv[1], base), base)
    if len(sys.argv) == 2:
        print(json.dumps(data, ensure_ascii=False), digest(data))
    elif len(sys.argv) == 3:
        pin(data, sys.argv[2])
    else:
        raise SystemExit(2)
