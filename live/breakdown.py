"""Local, immutable Orchestrator plans. No execution or approval semantics."""

import hashlib
import json
import os
import re
import secrets
import stat
from contextlib import contextmanager, suppress
from graphlib import TopologicalSorter
from pathlib import Path


def compare(previous: dict[str, str], current: dict[str, str]) -> dict[str, list[str]]:
    """Leave the interpretation of document changes to the Orchestrator."""
    return {
        "added": sorted(current.keys() - previous.keys()),
        "changed": sorted(
            p for p in previous.keys() & current.keys() if previous[p] != current[p]
        ),
        "removed": sorted(previous.keys() - current.keys()),
    }


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def _digest(value):
    return hashlib.sha256(_encode(value)).hexdigest()


_ACTIONABLE = {"add", "modify", "remove"}
_STATES = _ACTIONABLE | {"covered", "in_progress", "out_of_scope", "uncertain"}


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(field)
    return value


def _items(value, field, *, optional=False):
    if not isinstance(value, list) or not (value or optional):
        raise ValueError(field)
    return value


def _texts(record, field, *, optional=False):
    items = _items(record.get(field), field, optional=optional)
    values = {_text(item, field) for item in items}
    if len(values) != len(items):
        raise ValueError(f"duplicate {field}")
    return values


# Only inert, explicitly descriptive extensions; no arbitrary nested controls.
_DESCRIPTIONS = {
    "description",
    "summary",
    "notes",
    "rationale",
    "impact",
    "risks",
    "assumptions",
    "sources",
    "evidence",
    "paths",
    "path",
    "before",
    "after",
    "exclusions",
    "shared_surfaces",
    "constraints",
    "examples",
    "references",
    "open_questions",
}


def _record(record, fields, structured=()):
    if not isinstance(record, dict) or not set(fields) <= record.keys():
        raise ValueError("incomplete record")
    for key in fields:
        _text(record.get(key), key)
    for key in record.keys() - set(fields) - set(structured):
        if key not in _DESCRIPTIONS:
            raise ValueError("unsupported plan field")
        if isinstance(record[key], list):
            _texts(record, key, optional=True)
        else:
            _text(record[key], key)


def _validate(breakdown, tasks):
    _record(breakdown, ("scope", "cut_review"), ("changes", "contracts", "evidence"))
    _texts(breakdown, "evidence")
    contracts = breakdown.get("contracts")
    if not isinstance(contracts, dict) or not all(
        isinstance(k, str) and k.strip() for k in contracts
    ):
        raise ValueError("contracts")
    for text in contracts.values():
        _text(text, "contract")
    changes = {}
    for change in _items(breakdown.get("changes"), "changes"):
        _record(change, ("id", "state", "reason"))
        if change["state"] not in _STATES:
            raise ValueError("change state")
        if change["id"] in changes:
            raise ValueError("duplicate change")
        changes[change["id"]] = change["state"]

    actionable = {key for key, state in changes.items() if state in _ACTIONABLE}
    covered = set()
    graph = {}
    for task in _items(tasks, "tasks", optional=True):
        _record(
            task,
            ("id", "title", "delivers", "verification"),
            ("requirements", "depends_on", "contracts", "acceptance", "context"),
        )
        if task["id"] in graph:
            raise ValueError("duplicate task")
        graph[task["id"]] = _texts(task, "depends_on", optional=True)
        covered.update(_texts(task, "requirements"))
        if not _texts(task, "contracts", optional=True) <= contracts.keys():
            raise ValueError("unknown contract")
        _texts(task, "acceptance")
        _texts(task, "context")
    if covered != actionable:
        raise ValueError("requirements must cover exactly the actionable changes")
    if any(not parents <= graph.keys() for parents in graph.values()):
        raise ValueError("unknown dependency")
    TopologicalSorter(graph).prepare()  # CycleError is a ValueError.


def _plan(repository, revision, commit, breakdown, tasks):
    _validate(breakdown, tasks)
    plan = {
        "repository": _text(repository, "repository"),
        "revision": _text(revision, "revision"),
        "commit": _text(commit, "commit"),
        "breakdown": breakdown,
        "tasks": tasks,
        "state": "planned",
        "started": False,
    }
    plan["plan_id"] = _digest(plan)
    return plan


@contextmanager
def _directory(folder, *, create=False):
    """Pin every component, including the parent during first publication."""
    if ".." in folder.parts:
        raise ValueError("unsafe plan directory")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(folder.anchor or ".", flags)
    try:
        for index, part in enumerate(folder.parts, start=1):
            if part == folder.anchor:
                continue
            last = index == len(folder.parts)
            if last and create:
                with suppress(FileExistsError):
                    os.mkdir(part, 0o700, dir_fd=fd)
            try:
                child = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if create or not last:
                    raise
                yield None
                return
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def _publish(store, name, data):
    # Hard-link a fully written inode, never overwrite a concurrent winner.
    temp = "." + secrets.token_hex(16)
    fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=store)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        with suppress(FileExistsError):
            os.link(
                temp, name, src_dir_fd=store, dst_dir_fd=store, follow_symlinks=False
            )
    finally:
        os.unlink(temp, dir_fd=store)


def _load(store, name, repository, revision, plan_id):
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=store)
    except FileNotFoundError as e:
        raise ValueError("plan not found") from e
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("not a regular plan file")
        raw = source.read()
    record = json.loads(raw)
    if (
        not isinstance(record, dict)
        or not {"commit", "breakdown", "tasks"} <= record.keys()
    ):
        raise ValueError("invalid plan")
    plan = _plan(
        repository, revision, record["commit"], record["breakdown"], record["tasks"]
    )
    if plan["plan_id"] != plan_id or _encode(plan) != raw:
        raise ValueError("plan integrity")
    return plan


def save(
    folder: Path,
    repository: str,
    revision: str,
    commit: str,
    breakdown: dict,
    tasks: list[dict],
) -> dict:
    """Store a plan for the caller-verified revision and commit, without starting it."""
    plan = _plan(repository, revision, commit, breakdown, tasks)
    name = _digest([repository, revision]) + "." + plan["plan_id"] + ".json"
    with _directory(folder, create=True) as store:
        _publish(store, name, _encode(plan))
        return _load(store, name, repository, revision, plan["plan_id"])


def read(
    folder: Path, repository: str, revision: str, plan_id: str = ""
) -> dict | list[dict]:
    """Return one verified plan or summaries for exactly this repository and revision."""
    if not isinstance(plan_id, str) or (
        plan_id and not re.fullmatch("[0-9a-f]{64}", plan_id)
    ):
        raise ValueError("plan_id")
    prefix = _digest([repository, revision]) + "."
    with _directory(folder) as store:
        if store is None:
            if plan_id:
                raise ValueError("plan not found")
            return []
        if plan_id:
            return _load(
                store, prefix + plan_id + ".json", repository, revision, plan_id
            )
        summaries = []
        for name in sorted(os.listdir(store)):
            if name.startswith(prefix) and name.endswith(".json"):
                key = name[len(prefix) : -5]
                plan = _load(store, name, repository, revision, key)
                plan["scope"] = plan.pop("breakdown")["scope"]
                plan["task_count"] = len(plan.pop("tasks"))
                summaries.append(plan)
        return summaries
