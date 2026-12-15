"""Private CF pilot: fixed installation + repo; no bearer output or arbitrary routes."""

import contextlib
import os
import pathlib
import stat
import sys
import time

import fcntl
import re

P = pathlib.Path("/srv/code-factory-plus/admin/github-pilot")
HOST = "https://api.github.com"
REPO = "lucamarchiol/code-factory-plus-pilot"
R = "/repos/" + REPO
RID = 1495563307
A = {"delivery": (6207081, 192691994), "review": (6207103, 192692161)}


class Stop(Exception):
    pass


def must(ok, why):
    if not ok:
        raise Stop(why)


def req(t, method, path, body=None, status=200):
    import requests

    s = requests.Session()
    s.trust_env = False
    r = s.request(
        method,
        HOST + path,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + t,
            "X-GitHub-Api-Version": "2022-11-28",
        },
        json=body,
        allow_redirects=False,
        timeout=12,
    )
    if r.status_code != status:
        raise Stop(method + " " + path + " HTTP " + str(r.status_code))
    must("next" not in r.links, "pagination: refuse incomplete results")
    return r.json() if status != 204 else None


def pilot_permissions(role, expected, app, installed):
    # App registration can lead installation approval. Never add creation to pilot grants.
    if role == "delivery" and app == dict(expected, repository_creation="write"):
        return installed == expected or installed == app
    return app == installed == expected


def valid_scope(selection):
    return selection in ("selected", "all")


def target_request(permissions):
    return {"repository_ids": [RID], "permissions": permissions}


@contextlib.contextmanager
def scoped(role, permissions):
    must(os.uname().nodename.split(".")[0] == "hermes-100", "wrong host")
    if os.geteuid() == 0:
        k = P / "keys" / (role + ".pem")
        must(
            P.resolve() == P
            and k.resolve() == k
            and k.stat().st_uid == 0
            and stat.S_IMODE(k.stat().st_mode) == 0o600,
            "key mode",
        )
    else:
        # Unprivileged observer receives only a private systemd credential.
        must(
            role == "delivery"
            and permissions
            == {
                "contents": "read",
                "pull_requests": "read",
                "checks": "read",
                "issues": "read",
            },
            "observer read only",
        )
        k = pathlib.Path(os.environ["CREDENTIALS_DIRECTORY"]) / "delivery.pem"
        must(
            k.resolve() == k
            and k.parent.parent == pathlib.Path("/run/credentials")
            and k.stat().st_uid == 0
            and k.stat().st_gid == 0
            and stat.S_IMODE(k.stat().st_mode) in (0o400, 0o440)
            and os.access(k, os.R_OK),
            "credential mode",
        )
    app, installation = A[role]
    now = int(time.time())
    import jwt

    t = jwt.encode(
        {"iss": str(app), "iat": now - 60, "exp": now + 420},
        k.read_bytes(),
        algorithm="RS256",
    )
    info = req(t, "GET", "/app")
    slug = "lm-code-factory-" + role
    must(
        info["id"] == app
        and info["slug"] == slug
        and info["owner"]["login"] == "lucamarchiol",
        "app identity",
    )
    rows = req(t, "GET", "/app/installations?per_page=100")
    must(len(rows) == 1, "unexpected installations")
    i = rows[0]
    must(
        i["id"] == installation
        and i["app_id"] == app
        and i["account"]["login"] == "lucamarchiol"
        and not i["suspended_at"]
        and valid_scope(i["repository_selection"]),
        "installation identity or scope",
    )
    expected = {
        "metadata": "read",
        "actions": "read",
        "checks": "read",
        "statuses": "read",
        "contents": "read",
        "pull_requests": "write",
    }
    if role == "delivery":
        expected.update(contents="write", issues="write")
    else:
        expected.update(checks="write")
    print(
        role,
        "signed JWT OK",
        app,
        installation,
        "permissions",
        i["permissions"],
        flush=True,
    )
    must(
        pilot_permissions(role, expected, info["permissions"], i["permissions"]),
        "unexpected app permissions",
    )
    must(
        all(
            n in expected and v in ("read", expected[n]) for n, v in permissions.items()
        ),
        "denied permissions",
    )

    def mint(b):
        return req(
            t, "POST", f"/app/installations/{installation}/access_tokens", b, 201
        )

    # Resolve the fixed target without ever issuing an account-wide census token.
    try:
        binding = req(t, "GET", R + "/installation")
    except Stop as exc:
        if str(exc) == "GET " + R + "/installation HTTP 404":
            raise Stop("pilot_unavailable") from exc
        raise
    must(binding["id"] == installation and binding["app_id"] == app, "target mismatch")
    x = mint(target_request(permissions))
    token = x["token"]
    try:
        must(
            {**x["permissions"], "metadata": "read"}
            == {**permissions, "metadata": "read"},
            "token permissions",
        )
        repo = req(token, "GET", R)
        must(
            repo["id"] == RID and repo["private"] and repo["full_name"] == REPO,
            "target mismatch",
        )
        print(role, "pilot only; temporary permissions", x["permissions"], flush=True)
        yield token
    finally:
        req(token, "DELETE", "/installation/token", status=204)
        print(role, "operation token revoked HTTP 204", flush=True)


NAME = "CF Independent Review"
BOT = 368853460
APPS = {"cf-pilot-python": 15368, NAME: 6207103}


def require_rules(rows):
    cfg = {r["type"]: r.get("parameters", {}) for r in rows}
    must(
        len(rows) == len(cfg)
        and {"deletion", "non_fast_forward", "pull_request", "required_status_checks"}
        <= set(cfg),
        "rules missing or ambiguous",
    )
    sc = cfg["required_status_checks"]
    pr = cfg["pull_request"]
    must(
        sc["strict_required_status_checks_policy"]
        and pr["allowed_merge_methods"] == ["squash"]
        and pr["required_review_thread_resolution"],
        "branch policy",
    )
    must(
        sorted(
            (x["context"], x["integration_id"]) for x in sc["required_status_checks"]
        )
        == sorted(APPS.items()),
        "required producers",
    )


def verdict(v, head, author):
    rows = [
        r
        for r in v
        if r["state"] not in ("COMMENTED", "PENDING") and r["commit_id"] == head
    ]
    must(
        rows
        and rows[-1]["state"] == "APPROVED"
        and rows[-1]["user"]["id"] == BOT
        and rows[-1]["user"]["login"] == "lm-code-factory-review[bot]"
        and rows[-1]["user"]["type"] == "Bot"
        and author != BOT
        and not any(r["state"] == "CHANGES_REQUESTED" for r in rows),
        "missing or disputed independent review",
    )
    return rows[-1]


def live(t, num, head, base, history=False):
    require_rules(req(t, "GET", R + "/rules/branches/dev"))
    pr = req(t, "GET", R + "/pulls/" + str(num))
    must(
        pr["head"]["sha"] == head
        and pr["base"]["sha"] == base
        and pr["base"]["ref"] == "dev"
        and pr["head"]["repo"]["id"] == RID
        and pr["base"]["repo"]["id"] == RID
        and not pr["draft"],
        "PR changed",
    )
    if history:
        must(pr["merged"] and pr["state"] == "closed", "not merged")
    else:
        must(
            pr["state"] == "open" and not pr["auto_merge"] and not pr["merged"],
            "candidate unavailable",
        )
        br = req(t, "GET", R + "/branches/dev")
        must(br["protected"] and br["commit"]["sha"] == base, "base advanced")
        compare = req(t, "GET", R + "/compare/" + base + "..." + head)
        must(
            compare["status"] == "ahead"
            and compare["merge_base_commit"]["sha"] == base,
            "outdated base",
        )
    v = verdict(
        req(t, "GET", R + "/pulls/" + str(num) + "/reviews?per_page=100"),
        head,
        pr["user"]["id"],
    )
    c = req(
        t, "GET", R + "/commits/" + head + "/check-runs?per_page=100&filter=latest"
    )["check_runs"]
    ci = [x for x in c if x["name"] == "cf-pilot-python"]
    must(
        len(ci) == 1
        and ci[0]["app"]["id"] == 15368
        and ci[0]["head_sha"] == head
        and ci[0]["status"] == "completed"
        and ci[0]["conclusion"] == "success",
        "CI not validated",
    )
    checks = [x for x in c if x["name"] == NAME]
    ref = f"{RID}:pr:{num}:{base}:{head}"
    must(len(checks) <= 1, "ambiguous check")
    if checks:
        x = checks[0]
        must(
            x["app"]["id"] == APPS[NAME]
            and x["head_sha"] == head
            and x["external_id"] == ref
            and x["details_url"] == v["html_url"]
            and x["status"] == "completed"
            and x["conclusion"] == "success",
            "stale or invalid check",
        )
        print("check verified", x["id"], "review", v["id"], "PR", num, head)
    return v, ref, bool(checks)


def main(action, num, head, base):
    must(
        action in ("audit-merged", "verify", "publish")
        and num > 0
        and all(re.fullmatch("[a-f0-9]{40}", h) for h in (head, base)),
        "usage: audit-merged|verify|publish NUMBER HEAD BASE",
    )
    os.umask(0o077)
    lock = (P / "review.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    with scoped(
        "review",
        {
            "contents": "read",
            "checks": "write" if action == "publish" else "read",
            "pull_requests": "read",
        },
    ) as t:
        v, ref, existing = live(t, num, head, base, action == "audit-merged")
        if existing:
            return
        must(action == "publish", "missing check")
        receipt = P / f"check-{num}-{head}.pending"
        with receipt.open("x") as out:
            out.write(ref)
        req(
            t,
            "POST",
            R + "/check-runs",
            {
                "name": NAME,
                "external_id": ref,
                "head_sha": head,
                "status": "completed",
                "conclusion": "success",
                "details_url": v["html_url"],
                "output": {
                    "title": "Independent review approved",
                    "summary": f"Validated review {v['id']} on PR {num}, exact head and base, mandatory CI from app 15368.",
                },
            },
            201,
        )
        must(live(t, num, head, base)[2], "receipt not confirmed")
        receipt.rename(receipt.with_suffix(".confirmed"))


if __name__ == "__main__":
    try:
        main(sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4])
    except Stop as e:
        print("STOP", e)
        sys.exit(1)
    except Exception as e:
        print("STOP: reconcile", type(e).__name__)
        sys.exit(1)
