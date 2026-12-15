"""One fixed, fail-closed merge and a separately recoverable board closure."""

import os, sys, fcntl

if __name__ == "__main__":
    sys.path.insert(0, "/opt/cf-pilot")
import serial_delivery as d
import pilot_acceptance as auth
from review_gate import R, req, scoped, must, live, REPO

H = "adbdfb187a40da1f330e38d5c5dedb79a4c6f0ea"
URL = "https://github.com/" + REPO + "/pull/5"


def verified_merge(t):
    p = req(t, "GET", R + "/pulls/5")
    br = req(t, "GET", R + "/branches/dev")
    oid = br["commit"]["sha"]
    must(
        p["merged"]
        and p["merge_commit_sha"] == oid
        and p["merged_by"]["login"] == d.DELIVERY
        and p["head"]["sha"] == H
        and p["base"]["ref"] == "dev"
        and br["protected"],
        "merge verification",
    )
    commit = req(t, "GET", R + "/commits/" + oid)
    must(
        [x["sha"] for x in commit["parents"]] == [d.BASE]
        and commit["commit"]["tree"]["sha"]
        == req(t, "GET", R + "/commits/" + H)["commit"]["tree"]["sha"],
        "wrong tree",
    )
    return oid


def merge(x):
    must(not (d.D / "merge.pending").exists(), "reconcile before retry")
    d.files()
    auth.audit(5, H)
    with scoped(
        "delivery", dict(contents="write", checks="read", pull_requests="read")
    ) as t:
        p, _ = d.exact(t, x)
        must(p["mergeable_state"] == "clean" and p["mergeable"], "not clean")
        v, _, ok = live(t, 5, H, d.BASE)
        must(
            ok and v["id"] == d.load("review.json") and v["id"] == 6338521151,
            "review drift",
        )
        d.rules(t)
        d.record("merge.pending", H)
        r = req(
            t,
            "PUT",
            R + "/pulls/5/merge",
            dict(
                sha=H,
                merge_method="squash",
                commit_title="feat: first_word with Unicode whitespace (#5)",
            ),
        )
        must(r["merged"] and verified_merge(t) == r["sha"], "merge result")
        d.record("merge.json", r["sha"])
        print("MERGED", r["sha"])


def close():
    with scoped(
        "delivery", dict(contents="read", checks="read", pull_requests="read")
    ) as t:
        oid = verified_merge(t)
        must(
            oid == d.load("merge.json") and live(t, 5, H, d.BASE, True)[2],
            "receipt mismatch",
        )
    must(
        d.c.git("rev-parse", "dev", root=d.c.REPO) == oid
        and not d.c.git("diff", "--name-only", oid, d.LOCAL)
        and not d.c.git("status", "--porcelain", root=d.c.REPO),
        "sync first",
    )
    must(d.c.test(d.files(), "green") == 13, "regression")
    with scoped("delivery", dict(issues="write")) as t:
        path = R + "/issues/4"
        issue = req(t, "GET", path)
        must(
            d.ID in issue["body"] and issue["user"]["login"] == d.DELIVERY,
            "issue mismatch",
        )
        if issue["state"] == "open":
            req(t, "PATCH", path, dict(state="closed", state_reason="completed"))
        must(req(t, "GET", path)["state_reason"] == "completed", "issue still open")
    auth.audit(5, H, d.ID)
    d.record("done.json", dict(merge=oid, card=d.ID))
    print("DONE", d.ID, oid)


if __name__ == "__main__":
    d.guard()
    lock = (d.D.parent / "serial.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    x = d.load("pr.json")
    must(
        x == dict(head=H, number=5, url=URL) and d.load("issue.json") == 4,
        "target mismatch",
    )
    if sys.argv[1] == "merge":
        merge(x)
    elif sys.argv[1] == "close":
        close()
    else:
        raise SystemExit(2)
