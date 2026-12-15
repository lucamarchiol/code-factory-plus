"""Private-only bootstrap: Desktop receipt reader and isolated GitHub writer."""

import base64, hashlib, json, os, re, socket, sqlite3, sys, time
from pathlib import Path
from contextlib import contextmanager, closing

HOME = Path("/home/codefactory/.hermes")
ROOT = Path("/var/lib/cf-create")


def check(value):
    if not value:
        raise ValueError("rejected")


def validate(repo, rev):
    check(
        re.fullmatch(r"lucamarchiol/[a-z0-9][a-z0-9_.-]{0,99}", repo)
        and not repo.endswith((".git", "."))
        and repo
        not in (
            "lucamarchiol/code-factory-plus-pilot",
            "lucamarchiol/code-factory-plus",
        )
    )
    check(re.fullmatch("[a-f0-9]{64}", rev))


def phrase(repo, rev):
    validate(repo, rev)
    return f"Confermo creazione privata {repo} e caricamento SPEC.md {rev}"


def consent(db, repo, rev, now):
    line = phrase(repo, rev)
    row = db.execute(
        """select m.id,m.session_id,m.content,m.timestamp from messages m join sessions s on m.session_id=s.id where m.role='user' and s.source='local' and s.created_source='desktop' and s.profile_name='software-architect' order by m.id desc limit 1"""
    ).fetchone()
    if not row or row[2].strip() != line or not 0 <= now - row[3] <= 900:
        return False
    mid, sid = row[:2]
    offer = db.execute(
        "select id,role,content from messages where session_id=? and id<? and role in ('assistant','user') order by id desc limit 1",
        (sid, mid),
    ).fetchone()
    if not offer or offer[1] != "assistant" or line not in (offer[2] or ""):
        return False
    tool = db.execute(
        "select role,content from messages where session_id=? and id<? and (role='user' or (role='tool' and tool_name='mcp__factory__save_design')) order by id desc limit 1",
        (sid, offer[0]),
    ).fetchone()
    return bool(tool and tool[0] == "tool" and rev in (tool[1] or ""))


def read_request(repo, rev):
    validate(repo, rev)
    with closing(
        sqlite3.connect(
            (HOME / "profiles/software-architect/state.db").as_uri() + "?mode=ro",
            uri=True,
        )
    ) as db:
        if not consent(db, repo, rev, time.time()):
            return {"state": "confirmation_required"}
    p = HOME / "cf2/project-drafts" / (rev + ".json")
    check(p.resolve() == p and p.is_file() and p.stat().st_size < 250000)
    raw = p.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == rev)
    return {"draft": base64.b64encode(raw).decode()}


def request(channel, repo, rev):
    validate(repo, rev)
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(12 if channel == "cf-spec" else 80)
        s.connect("/run/" + channel + ".sock")
        s.sendall(json.dumps([repo, rev]).encode() + b"\n")
        return json.loads(s.makefile("rb").readline(400000))


def reserve(folder, rev):
    with (folder / rev).open("x") as f:
        f.write("pending")
        f.flush()
        os.fsync(f.fileno())


def publish(repo, rev, spec):
    import jwt

    sys.path.insert(0, "/opt/cf-pilot")
    from review_gate import req, A

    app, inst = A["delivery"]
    now = int(time.time())
    key = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "delivery.pem"
    check(
        key.resolve() == key
        and key.parent.parent == Path("/run/credentials")
        and key.stat().st_uid == 0
    )
    signed = jwt.encode(
        dict(iss=str(app), iat=now - 60, exp=now + 420),
        key.read_bytes(),
        algorithm="RS256",
    )
    path = f"/app/installations/{inst}"
    i = req(signed, "GET", path)
    check(
        i["id"] == inst
        and i["app_id"] == app
        and i["account"]["login"] == "lucamarchiol"
        and not i["suspended_at"]
        and i["permissions"].get("repository_creation") == "write"
        and i["repository_selection"] == "all"
    )

    @contextmanager
    def grant(permissions, rid=None):
        body = dict(permissions=permissions)
        if rid is not None:
            body["repository_ids"] = [rid]
        grant = req(signed, "POST", path + "/access_tokens", body, 201)
        t = grant["token"]
        try:
            check(
                {"metadata": "read", **grant["permissions"]}
                == dict(permissions, metadata="read")
            )
            yield t
        finally:
            req(t, "DELETE", "/installation/token", status=204)

    name = repo.split("/")[1]
    url = "/repos/" + repo
    with grant({"repository_creation": "write"}) as token:
        reserve(ROOT, rev)
        r = req(
            token,
            "POST",
            "/user/repos",
            dict(
                name=name,
                private=True,
                auto_init=True,
                has_wiki=False,
                has_projects=False,
            ),
            201,
        )
        check(
            r["private"] is True
            and r["full_name"] == repo
            and r["owner"]["id"] == i["account"]["id"]
        )
        rid = r["id"]
        check(type(rid) is int and rid > 0)
        (ROOT / (rev + ".id")).write_text(str(rid))
    with grant({"contents": "write"}, rid) as token:

        def identity():
            x = req(token, "GET", url)
            check(
                x["id"] == rid
                and x["private"] is True
                and x["full_name"] == repo
                and x["default_branch"] == r["default_branch"]
            )

        identity()
        p = url + "/contents/SPEC.md"
        data = spec.encode()
        result = req(
            token,
            "PUT",
            p,
            dict(
                branch=r["default_branch"],
                message="Add confirmed project specification",
                content=base64.b64encode(data).decode(),
            ),
            201,
        )
        identity()
        saved = req(token, "GET", p)
        check(
            saved["sha"] == result["content"]["sha"]
            and base64.b64decode(saved["content"]) == data
        )
    return dict(
        state="verified",
        created=True,
        published=True,
        repository=repo,
        revision=rev,
        commit=result["commit"]["sha"],
        private=True,
        approved_for_plan=False,
    )


def execute(repo, rev):
    validate(repo, rev)
    receipt = ROOT / (rev + ".json")
    if receipt.exists():
        saved = json.loads(receipt.read_bytes())
        check(saved["repository"] == repo and saved["revision"] == rev)
        return saved
    if (ROOT / rev).exists():
        return {"state": "reconcile_required"}
    result = request("cf-spec", repo, rev)
    if "draft" not in result:
        return {"state": "confirmation_required"}
    raw = base64.b64decode(result["draft"], validate=True)
    check(hashlib.sha256(raw).hexdigest() == rev)
    row = json.loads(raw)
    check(
        row["repository"] == repo
        and row["new_repository"] is True
        and 100 <= len(row["spec"].strip()) <= 32000
    )
    result = publish(repo, rev, row["spec"])
    receipt.write_text(json.dumps(result))
    return result


if __name__ == "__main__":
    try:
        repo, rev = json.loads(sys.stdin.buffer.readline(512))
        validate(repo, rev)
        result = {"reader": read_request, "writer": execute}[sys.argv[1]](repo, rev)
    except Exception as e:
        print("bootstrap", type(e).__name__, file=sys.stderr)
        result = {"state": "verification_required"}
    print(json.dumps(result), flush=True)
