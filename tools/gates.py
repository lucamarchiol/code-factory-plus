"""Pure decisions for a trusted adapter. No network, state or authorization."""

import re

from runtime import PLAN


def review_ready(*, repo, number, head, required, pr, checks):
    """Use the current PR and the latest unambiguous check runs, not webhook payloads."""
    if not (
        isinstance(repo, str)
        and re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo)
        and type(number) is int
        and number > 0
        and isinstance(head, str)
        and re.fullmatch(r"[0-9a-f]{40}", head)
        and isinstance(pr, dict)
        and pr.get("repo") == repo
        and type(pr.get("number")) is int
        and pr["number"] == number
        and pr.get("head") == head
        and pr.get("state") == "OPEN"
        and pr.get("base") == "dev"
        and pr.get("draft") is False
        and isinstance(required, list)
        and required
        and isinstance(checks, list)
        and all(isinstance(row, dict) for row in checks)
    ):
        return False
    seen = set()
    for key in required:
        if not isinstance(key, (list, tuple)) or len(key) != 2:
            return False
        name, app = key
        if (
            not isinstance(name, str)
            or not name.strip()
            or name in seen
            or type(app) is not int
            or app <= 0
        ):
            return False
        seen.add(name)
        rows = [row for row in checks if row.get("name") == name]
        if len(rows) != 1:
            return False
        row = rows[0]
        if (
            type(row.get("app")) is not int
            or row["app"] != app
            or row.get("sha") != head
            or row.get("result") != "success"
        ):
            return False
    return True


def heartbeat(event, minutes, delivery):
    """Classify one observed episode, after native recovery and receipt reconciliation."""
    if (
        type(minutes) is not int
        or minutes < 0
        or delivery not in ("new", "changed", "delivered")
    ):
        raise ValueError("Stato o ricevuta da riconciliare")
    if event in ("healthy", "recovering", "expected_wait"):
        due = False
    elif event in ("source_error", "retry_exhausted", "inconsistent_effect"):
        due = True
    elif event in ("pending_ci", "handoff", "stalled"):
        due = minutes >= PLAN["monitor"][event + "_minutes"]
    else:
        raise ValueError("Evento non classificato")
    return {"wakeAgent": due and delivery != "delivered"}
