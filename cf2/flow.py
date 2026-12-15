"""Pure receipt checks, shared between approval, integration and recovery."""

import re

from .worker import require


def green(ci, code, head, tree, script, run):
    require(
        re.fullmatch("[a-f0-9]{40}", head)
        and code["role"] == "coder"
        and code["run"] == run
        and code["head"] == head,
        "delivery mismatch",
    )
    require(
        ci["sha"] == head
        and ci["tree"] == tree
        and ci["script"] == script
        and type(ci["status"]) is int
        and ci["status"] == 0,
        "CI pending, failed or stale",
    )


def verdict(code, review, head, run):
    require(
        code["head"] == review["input"] == review["head"] == head
        and code["role"] == "coder"
        and review["role"] == "reviewer"
        and code["session"] != review["session"]
        and review["run"] == run
        and run != code["run"],
        "review mismatch",
    )
    header, _, reason = review["summary"].strip().partition("\n")
    require(
        reason.strip()
        and header in ("APPROVE " + head, "CHANGES " + head, "BLOCKED " + head),
        "unverified verdict",
    )
    return header.split()[0]
