"""Deterministic policy adapters; no scheduling and no model access."""

import re
from subprocess import CalledProcessError

from cf2.policy import fingerprint
from cf2.worker import ROLES, require
from tools.runtime import quota_action, resolve


def resolve_collision(repo, log, job, target, head):
    require(all(re.fullmatch("[a-f0-9]{40}", sha) for sha in [target, head]), "SHA")
    try:
        repo.git("merge-tree", "--write-tree", target, head)
    except CalledProcessError as e:
        if e.returncode != 1:
            return "reconcile"
        return "owner" if log.reject(job, head, "conflict") >= 2 else "rework"
    return "clean"


def eligibility(remaining, exhausted, overrides):
    if any(
        overrides.get(k) is not None
        for k in ("model_override", "provider_override", "reasoning_effort")
    ):
        return "deny"
    return quota_action(remaining, exhausted=exhausted)


def escalation(log, job, role, trigger, run, authorized):
    require(role in ROLES, "role")
    resolved = resolve(role, trigger)["agent"]["reasoning_effort"]
    if trigger is not None:
        require(authorized is True and run, "technical escalation consent")
        action = "effort:" + role
        require(log.reserve(job, action, run) == "send", "already consumed")
        log.confirm(job, action, run, resolved)
    return resolved


def proposal(log, skill, change):
    scope = fingerprint(skill, change)
    if log.reserve("catalog", scope, scope) != "send":
        return False
    log.confirm("catalog", scope, scope, change)
    return True
