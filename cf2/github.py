"""Read-only GitHub boundary. No agent access to the caller's gh identity."""

import json
import re
import subprocess as sp
import time

from .policy import classify, fingerprint
from .worker import require


def get(path, pages=False):
    cmd = ["gh", "api", "--hostname", "github.com", "--method", "GET", path]
    if pages:
        cmd += ["--paginate", "--slurp"]
    result = json.loads(sp.check_output(cmd, timeout=45, stderr=sp.DEVNULL))
    if pages:
        require(
            isinstance(result, list) and all(isinstance(p, list) for p in result),
            "incomplete",
        )
        return [r for page in result for r in page]
    return result


class Snapshot:
    def __init__(self, name, number, reader=get):
        require(
            re.fullmatch(r"[a-zA-Z0-9-]+/[A-Za-z0-9_.-]+", name)
            and name.split("/")[1] not in (".", "..")
            and type(number) is int
            and number > 0,
            "repository",
        )
        self.name = name
        self.number = number
        self.reader = reader

    def read(self, previous=None):
        stamp = int(time.time())
        path = "repos/" + self.name
        try:
            repo = self.reader(path)
            require(
                repo["id"] == self.number and repo["full_name"] == self.name, "identity"
            )
            rows = self.reader(path + "/issues?state=all&per_page=100", True)
            items = []
            for x in rows:
                n = x["number"]
                require(type(n) is int and n > 0, "issue")
                row = {k: x[k] for k in ("number", "title", "updated_at", "state")}
                row.update(
                    assignees=[a["id"] for a in x["assignees"]],
                    author=x["user"]["id"],
                    revision=fingerprint(x["title"], x["body"], x["updated_at"]),
                    labels=[a["name"] for a in x["labels"]],
                )
                if x["comments"]:
                    comments = self.reader(
                        path + f"/issues/{n}/comments?per_page=100", True
                    )
                    require(len(comments) == x["comments"], "discussion drift")
                    row["discussion"] = fingerprint(comments)
                if "pull_request" in x:
                    pr = self.reader(path + f"/pulls/{n}")
                    head = pr["head"]["sha"]
                    require(
                        re.fullmatch("[a-f0-9]{40}", head)
                        and pr["base"]["repo"]["id"] == self.number
                        and pr["number"] == n,
                        "pr drift",
                    )
                    row.update(
                        pr=True,
                        head=head,
                        base=pr["base"]["ref"],
                        merged=bool(pr["merged"]),
                        draft=pr["draft"],
                        merge=pr.get("merge_commit_sha") if pr["merged"] else None,
                    )
                    checks = self.reader(
                        path + f"/commits/{head}/check-runs?per_page=100"
                    )
                    require(
                        checks["total_count"] == len(checks["check_runs"]),
                        "partial checks",
                    )
                    row["checks"] = [
                        (c["name"], c["app"]["id"], c["head_sha"], c["conclusion"])
                        for c in checks["check_runs"]
                    ]
                    row["review_digest"] = fingerprint(
                        self.reader(path + f"/pulls/{n}/reviews?per_page=100", True),
                        self.reader(path + f"/pulls/{n}/comments?per_page=100", True),
                    )
                items.append(row)
            if previous:
                require(
                    set(previous) <= {str(x["number"]) for x in items},
                    "missing issue",
                )
            return dict(
                classify(items, previous),
                complete=True,
                scope="issues, pull requests, comments, reviews, check runs",
                repo=self.name,
                at=stamp,
                items=items,
            )
        except (OSError, sp.SubprocessError, ValueError, TypeError, KeyError) as e:
            return {
                "complete": False,
                "repo": self.name,
                "at": stamp,
                "error": type(e).__name__,
                "decision": "reconcile",
            }
