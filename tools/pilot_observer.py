"""One fixed, read-only snapshot. Ignore client input, expose no comments, URLs or secrets."""

import contextlib, sys, json, time, os

sys.path.insert(0, "/opt/cf-pilot")
from review_gate import R, req, scoped, require_rules, APPS, must, RID


def snapshot():
    with scoped(
        "delivery",
        dict(contents="read", pull_requests="read", checks="read", issues="read"),
    ) as t:

        def get(path):
            return req(t, "GET", R + path)

        repo = get("")
        must(
            repo["private"] and repo["id"] == RID,
            "scope",
        )
        require_rules(get("/rules/branches/dev"))
        br = get("/branches/dev")
        must(br["protected"], "unprotected")
        prs = get("/pulls?state=open&base=dev&per_page=100")
        must(len(prs) <= 10, "too many candidates")
        results = []
        for p in prs:
            h = p["head"]["sha"]
            runs = get("/commits/" + h + "/check-runs?per_page=100")["check_runs"]
            checks = {}
            for name, owner in APPS.items():
                matches = [r for r in runs if r["name"] == name]
                checks[name] = "missing"
                if matches:
                    must(
                        len(matches) == 1
                        and matches[0]["head_sha"] == h
                        and matches[0]["app"]["id"] == owner,
                        "wrong producer",
                    )
                    checks[name] = matches[0]["conclusion"] or matches[0]["status"]
            results.append(
                dict(number=p["number"], head=h, checks=checks, draft=p["draft"])
            )
        issues = [
            x["number"]
            for x in get("/issues?state=open&per_page=100")
            if "pull_request" not in x
        ]
        return dict(
            ok=True,
            auto_merge_setting=repo.get("allow_auto_merge"),
            dev=br["commit"]["sha"],
            prs=results,
            issues=issues,
            at=int(time.time()),
        )


if __name__ == "__main__":
    try:
        with contextlib.redirect_stdout(sys.stderr):
            data = snapshot()
    except Exception as e:
        print("observer error", type(e).__name__, file=sys.stderr)
        data = dict(
            ok=False,
            error="pilot_unavailable"
            if str(e) == "pilot_unavailable"
            else "source_error",
        )
    print(json.dumps(data), flush=True)
