"""Internal consumption of an already approved cf-docs-v1 proposal. No entry point.

The server owns the immutable input, one Attempt per publication and a pre-scoped
GitHub request callable (method, absolute API path, JSON body, expected status).
List responses are (rows, has_next), as in project_github._request. No grant is
requested here. Nothing in this module establishes consent or reads private state.
"""

import base64
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from threading import Lock

from .project_github import (
    _blob_id,
    _key,
    _positive,
    _safe_path,
    _sha,
    validate_outgoing,
)


@dataclass(frozen=True)
class Approved:
    repository: str
    repository_id: int
    base_ref: str
    base: str
    t0: str
    t1: str
    key: str
    documents: tuple  # immutable (destination, original bytes) pairs
    title: str
    body: str
    relevant: tuple  # issue/PR numbers whose discussions were reviewed
    work_digest: str  # canonical records described in _inventory


class Attempt:
    """Trusted session receipts, not an approval or a user-supplied retry ticket."""

    def __init__(self):
        self.lock = Lock()
        self.proposal = None
        self.pending = None
        self.created = False
        self.commit = None
        self.number = None


class Stopped(ValueError):
    """Safe diagnostic; never includes external response bodies."""


def require(ok, message="verification failed"):
    if not ok:
        raise Stopped(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


_RESERVED = {
    "agents",
    "agent",
    "claude",
    "gemini",
    "soul",
    "skill",
    "skills",
    "rules",
    "copilot-instructions",
    "pull_request_template",
    "issue_template",
    "instructions",
    "prompts",
    "commands",
    "hooks",
    "workflows",
    "plugins",
    "system",
    "memory",
    "user",
    "tools",
    "identity",
    "bootstrap",
    "heartbeat",
    "context",
    "cursorrules",
    "cline",
    "profiles",
    "handoff",
    "handoffs",
    "private",
    "agent-instructions",
    "agents-override",
}


def _document(path, raw):
    require(_safe_path(path) and path.endswith(".md") and len(path.encode()) <= 512)
    for part in path.split("/"):
        require(re.fullmatch(r"[\w-][\w .-]*", part) and not part.endswith((".", " ")))
        require(unicodedata.normalize("NFKC", part) == part)
        require(not set(re.split(r"[. ]", part.casefold())) & _RESERVED)
        require(
            not part.casefold().endswith(
                ("-instructions.md", "-prompt.md", ".rules.md")
            )
        )
        require(
            not re.search(
                r"(?:^|[_. -])(?:handoffs?|private)(?:[_. -]|$)", part, re.IGNORECASE
            )
        )
    require(type(raw) is bytes and len(raw) <= 1_000_000)
    text = raw.decode("utf-8")
    require(all(c.isprintable() or c in "\n\r\t" for c in text))
    validate_outgoing(path, text)


def _validate(p):
    require(
        re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", p.repository
        )
    )
    require(not p.repository.endswith((".", ".git")) and p.base_ref == "dev")
    _positive(p.repository_id)
    for oid in (p.base, p.t0, p.t1):
        _sha(oid)
    require(all(re.fullmatch("[0-9a-f]{64}", h) for h in (p.key, p.work_digest)))
    require(
        type(p.documents) is tuple
        and p.documents
        and all(type(pair) is tuple for pair in p.documents)
    )
    require(len(dict(p.documents)) == len(p.documents))
    for path, raw in p.documents:
        _document(path, raw)
    require(type(p.relevant) is tuple and len(set(p.relevant)) == len(p.relevant))
    for n in p.relevant:
        _positive(n)
    require(p.title and p.title.isprintable() and len(p.title) <= 256)
    require(
        all(c.isprintable() or c in "\n\r\t" for c in p.body)
        and len(p.body.encode()) <= 60000
    )
    validate_outgoing(p.title, p.body)


_MODES = {
    "040000": "tree",
    "100644": "blob",
    "100755": "blob",
    "120000": "blob",
    "160000": "commit",
}


def _tree(entries):
    """Re-hash every Git directory (including empty ones), without fetching siblings' blobs."""
    dirs = {"": {}}
    for path, (mode, oid) in entries.items():
        parent, _, name = path.rpartition("/")
        require(not parent or entries[parent][0] == "040000")
        dirs.setdefault(parent, {})[name] = (mode, oid)
        if mode == "040000":
            dirs.setdefault(path, {})
    computed = {}
    for prefix in sorted(dirs, key=len, reverse=True):
        records = []
        for name, (mode, oid) in dirs[prefix].items():
            key = name.encode()
            if mode == "040000":
                oid = computed[(prefix + "/" if prefix else "") + name]
            records.append(
                (
                    key + (b"/" if mode == "040000" else b"\0"),
                    mode.lstrip("0").encode() + b" " + key + b"\0" + bytes.fromhex(oid),
                )
            )
        raw = b"".join(value for _, value in sorted(records))
        computed[prefix] = hashlib.sha1(b"tree %d\0" % len(raw) + raw).hexdigest()
    return computed


def _read_tree(api, oid):
    data = api.get("/git/trees/" + _sha(oid) + "?recursive=1")
    require(data["sha"] == oid and data["truncated"] is False)
    entries = {}
    names = set()
    for row in data["tree"]:
        path = row["path"]
        mode = row["mode"]
        require(
            path.isprintable()
            and "\\" not in path
            and all(
                s and s.casefold() not in (".", "..", ".git") for s in path.split("/")
            )
        )
        key = _key(path)
        require(key not in names and _MODES[mode] == row["type"])
        names.add(key)
        entries[path] = mode, _sha(row["sha"])
    for path, actual in _tree(entries).items():
        require(actual == (entries[path][1] if path else oid), "incomplete tree")
    return entries


def _bytes(api, oid):
    data = api.get("/git/blobs/" + oid)
    require(
        data["encoding"] == "base64"
        and data["sha"] == oid
        and 0 <= data["size"] <= 1_000_000
    )
    raw = base64.b64decode("".join(data["content"].split()), validate=True)
    require(len(raw) == data["size"] and _blob_id(raw) == oid)
    return raw


def _verify_delta(p, api):
    entries = _read_tree(api, p.t0)
    names = {_key(k): k for k in entries}
    fields = [
        "cf-docs-v1",
        str(p.repository_id),
        p.repository,
        "dev",
        p.base,
        p.t0,
        p.t1,
    ]
    changes = {}
    for path, raw in sorted(p.documents, key=lambda x: x[0].encode()):
        parts = path.split("/")
        for i in range(len(parts)):
            prefix = "/".join(parts[: i + 1])
            k = _key(prefix)
            require(names.setdefault(k, prefix) == prefix, "ambiguous path")
            if prefix != path:
                require(entries.setdefault(prefix, ("040000", None))[0] == "040000")
        old = "-"
        new = _blob_id(raw)
        if path in entries:
            mode, old = entries[path]
            require(mode == "100644")
            _bytes(api, old)
        action = "A" if old == "-" else "=" if old == new else "M"
        if action != "=":
            changes[path] = (action, new, raw)
        entries[path] = ("100644", new)
        fields.extend((path, action, "100644", old, new, str(len(raw)), digest(raw)))
    require(
        _tree(entries)[""] == p.t1
        and digest(("\0".join(fields) + "\0").encode()) == p.key,
        "approved delta or manifest differs",
    )
    return changes


class _Api:
    def __init__(self, p, request):
        self.p, self._send = p, request
        self.root = "/repos/" + p.repository
        self.branch = "docs/proposta-" + p.key

    def request(self, *args):
        try:
            return self._send(*args)
        except Exception:  # noqa: BLE001, S110 -- never propagate transport diagnostics
            pass
        raise Stopped("incomplete GitHub operation; reconcile before retry")

    def get(self, path):
        return self.request("GET", self.root + path)

    def pages(self, path):
        sep = "&" if "?" in path else "?"
        for page in range(1, 10001):
            rows, more = self.get(f"{path}{sep}per_page=100&page={page}")
            require(type(rows) is list and type(more) is bool and len(rows) <= 100)
            yield from rows
            if not more:
                return
            require(len(rows) == 100, "partial page")
        raise Stopped("incomplete pagination")

    def identity(self):
        row = self.get("")
        p = self.p
        require(
            _positive(row["id"]) == p.repository_id
            and row["full_name"] == p.repository
            and row["owner"]["login"] == p.repository.split("/")[0]
            and row["private"] is True
            and row["visibility"] == "private",
            "repository mismatch",
        )

    def tip(self, name):
        row = self.get("/git/ref/heads/" + name)
        require(
            row["ref"] == "refs/heads/" + name and row["object"]["type"] == "commit"
        )
        return _sha(row["object"]["sha"])

    def head(self):
        refs, more = self.get("/git/matching-refs/heads/" + self.branch)
        require(type(refs) is list and more is False)
        if not refs:
            return None
        require(
            len(refs) == 1
            and refs[0]["ref"] == "refs/heads/" + self.branch
            and refs[0]["object"]["type"] == "commit"
        )
        oid = self.tip(self.branch)
        require(oid == refs[0]["object"]["sha"])
        return oid

    def commit(self, oid):
        row = self.get("/git/commits/" + _sha(oid))
        require(row["sha"] == oid)
        return row


def _inventory(api):
    """Compare approved issue/PR list and relevant detail; texts are inert data."""
    p = api.p
    evidence = []
    candidates = []
    seen = set()
    issue_prs = set()
    prs = set()
    for kind in ("issues", "pulls"):
        numbers = set()
        for row in api.pages("/" + kind + "?state=all&sort=created&direction=asc"):
            n = _positive(row["number"])
            require(n not in numbers)
            numbers.add(n)
            if kind == "issues" and "pull_request" in row:
                issue_prs.add(n)
                continue
            if kind == "pulls":
                prs.add(n)
                if row["head"]["ref"] == api.branch:
                    require(
                        row["head"]["repo"]
                        and row["head"]["repo"]["id"] == p.repository_id,
                        "ambiguous PR head",
                    )
                    candidates.append(n)
                    continue
            require(n not in seen)
            seen.add(n)
            record = [
                kind,
                n,
                row["state"],
                row["updated_at"],
                row["title"],
                row["body"],
            ]
            if kind == "pulls":
                record.extend(
                    [[row[side]["ref"], row[side]["sha"]] for side in ("base", "head")]
                )
            if n in p.relevant:
                details = api.get(f"/{kind}/{n}")
                require(
                    all(
                        details[k] == row[k]
                        for k in ("number", "state", "updated_at", "title", "body")
                    )
                )
                comments = list(api.pages(f"/issues/{n}/comments"))
                require(len(comments) == details["comments"])
                record.append(comments)
                if kind == "pulls":
                    for endpoint, count in [
                        ("reviews", None),
                        ("comments", "review_comments"),
                        ("files", "changed_files"),
                    ]:
                        rows = list(api.pages(f"/pulls/{n}/{endpoint}"))
                        require(count is None or len(rows) == details[count])
                        record.append(rows)
            evidence.append(record)
    require(
        issue_prs <= prs and set(p.relevant) <= seen and len(candidates) <= 1,
        "incomplete or conflicting PR inventory",
    )
    # An existing PR is only inspected, never modified. Inventory drift blocks writes.
    require(
        candidates
        or digest(
            json.dumps(
                sorted(evidence),
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode()
        )
        == p.work_digest,
        "concurrent work differs",
    )
    return candidates[0] if candidates else None


def _verify_documents(api, tree):
    entries = _read_tree(api, tree)
    for path, raw in api.p.documents:
        oid = _blob_id(raw)
        require(entries[path] == ("100644", oid) and _bytes(api, oid) == raw)


def _verify_head(api, head):
    p = api.p
    commit = api.commit(head)
    require([r["sha"] for r in commit["parents"]] == [p.base])
    require(commit["tree"]["sha"] == p.t1 and commit["message"] == p.title)
    _verify_documents(api, p.t1)


def _verify_pr(api, n, head, changes, *, merge_oid=None, merged_base=None):
    p = api.p
    row = api.get(f"/pulls/{n}")
    require(_positive(row["number"]) == n)
    expected_base = merged_base if merge_oid else p.base
    for side, ref, sha in [("base", "dev", expected_base), ("head", api.branch, head)]:
        end = row[side]
        require(
            _positive(end["repo"]["id"]) == p.repository_id
            and end["repo"]["full_name"] == p.repository
            and end["ref"] == ref
            and end["sha"] == sha
        )
    url = f"https://github.com/{p.repository}/pull/{n}"
    require(
        row["html_url"] == url
        and row["state"] == ("closed" if merge_oid else "open")
        and row["merged"] is (merge_oid is not None)
        and (merge_oid is None or row["merge_commit_sha"] == merge_oid)
        and row["commits"] == 1
        and row["title"] == p.title
        and row["body"] == p.body
        and row["changed_files"] == len(changes)
    )
    rows = list(api.pages(f"/pulls/{n}/files"))
    require(
        len(rows) == len(changes)
        and {r["filename"]: (r["status"], r["sha"]) for r in rows}
        == {
            path: ("added" if action == "A" else "modified", oid)
            for path, (action, oid, _) in changes.items()
        }
    )
    return {
        "repository_id": p.repository_id,
        "branch": api.branch,
        "commit": head,
        "number": n,
        "url": url,
    }


_MUTATION = """mutation($i: CreateCommitOnBranchInput!) { createCommitOnBranch(input:$i) { commit { oid tree { oid } } } }"""


MAX_COMMIT_JSON_BYTES = (
    4 * 1024 * 1024
)  # Local publication budget, not a GitHub guarantee.


def _commit_payload(api, changes):
    p = api.p
    reason = "commit payload exceeds publication budget"
    require(
        sum(len(raw) for _, _, raw in changes.values()) <= MAX_COMMIT_JSON_BYTES, reason
    )
    additions = [
        {"path": path, "contents": base64.b64encode(raw).decode("ascii")}
        for path, (_, _, raw) in changes.items()
    ]
    data = {
        "branch": {
            "repositoryNameWithOwner": p.repository,
            "branchName": api.branch,
        },
        "expectedHeadOid": p.base,
        "message": {"headline": p.title},
        "fileChanges": {"additions": additions},
    }
    payload = {"query": _MUTATION, "variables": {"i": data}}
    require(len(json.dumps(payload).encode()) <= MAX_COMMIT_JSON_BYTES, reason)
    return payload


def _apply(p, api, a):
    _validate(p)
    require(a.proposal is None or a.proposal == p, "different attempt")
    a.proposal = p
    changes = None
    payload = None
    # Loop only after a positively acknowledged write. Each iteration starts with GETs.
    for _ in range(4):
        api.identity()
        n = _inventory(api)
        head = api.head()
        if n:
            row = api.get(f"/pulls/{n}")
            require(row["number"] == n)
            for side, ref in [("head", api.branch), ("base", "dev")]:
                end = row[side]
                require(
                    end["ref"] == ref
                    and end["repo"]["id"] == p.repository_id
                    and end["repo"]["full_name"] == p.repository,
                    "PR destination differs",
                )
            if row["merged"] is True:
                oid = _sha(row["merge_commit_sha"])
                historical_head = _sha(row["head"]["sha"])
                require(a.number in (None, n) and a.commit in (None, historical_head))
                require(api.commit(p.base)["tree"]["sha"] == p.t0)
                changes = _verify_delta(p, api)
                require(0 < len(changes) <= 3000)
                _verify_head(api, historical_head)
                observed_base = _sha(row["base"]["sha"])
                status = "already merged; "
                if observed_base != p.base:
                    status += "base changed; "
                try:
                    _verify_documents(api, api.commit(oid)["tree"]["sha"])
                except (Stopped, KeyError, ValueError):
                    raise Stopped(
                        status + "resulting documents not verified at " + oid
                    ) from None
                _verify_pr(
                    api,
                    n,
                    historical_head,
                    changes,
                    merge_oid=oid,
                    merged_base=observed_base,
                )
                raise Stopped(status + "resulting documents verified at " + oid)
            require(row["state"] == "open", "closed PR")
        require(
            api.tip("dev") == p.base and api.commit(p.base)["tree"]["sha"] == p.t0,
            "base changed",
        )
        if changes is None:
            changes = _verify_delta(p, api)
            require(len(changes) <= 3000, "PR file list cannot be verified")
        if not changes:
            require(not n and not head and not a.pending and not a.created)
            api.identity()
            require(
                _inventory(api) is None
                and api.head() is None
                and api.tip("dev") == p.base
            )
            return {"repository_id": p.repository_id, "unchanged": True}
        if head and head != p.base:
            _verify_head(api, head)
        if n:
            require(
                head
                and head != p.base
                and a.number in (None, n)
                and a.commit in (None, head)
            )
            api.identity()
            require(_inventory(api) == n)
            receipt = _verify_pr(api, n, head, changes)
            require(api.tip("dev") == p.base and api.tip(api.branch) == head)
            a.number = n
            a.pending = None
            return receipt
        require(
            a.number is None and a.pending is None,
            "prior or uncertain write; no replay",
        )
        api.identity()
        require(
            _inventory(api) is None and api.tip("dev") == p.base and api.head() == head,
            "state changed",
        )
        if head in (None, p.base) and payload is None:
            payload = _commit_payload(api, changes)
        if head is None:
            require(not a.created and a.commit is None, "branch disappeared")
            ref = "refs/heads/" + api.branch
            a.pending = "branch"
            row = api.request(
                "POST", api.root + "/git/refs", {"ref": ref, "sha": p.base}, 201
            )
            require(
                row["ref"] == ref
                and row["object"]["type"] == "commit"
                and row["object"]["sha"] == p.base
            )
            a.created = True
        elif head == p.base:
            require(a.created and not a.commit, "unattributed or rewound branch")
            a.pending = "commit"
            response = api.request("POST", "/graphql", payload, 200)
            require("errors" not in response)
            commit = response["data"]["createCommitOnBranch"]["commit"]
            require(commit["tree"]["oid"] == p.t1)
            a.commit = _sha(commit["oid"])
        else:
            require(a.created and a.commit == head, "unattributed commit")
            a.pending = "pr"
            row = api.request(
                "POST",
                api.root + "/pulls",
                {
                    "head": api.branch,
                    "base": "dev",
                    "title": p.title,
                    "body": p.body,
                    "maintainer_can_modify": False,
                },
                201,
            )
            a.number = _positive(row["number"])
        a.pending = None
    raise Stopped("publication not verified")


def apply(proposal, request, attempt):
    """Call only within the trusted server's exclusive, still-authorized operation."""
    require(attempt.lock.acquire(blocking=False), "writer in flight")
    try:
        return _apply(proposal, _Api(proposal, request), attempt)
    except Stopped:
        raise
    except Exception:  # noqa: BLE001, S110 -- injected transport may include secrets in any exception
        pass
    finally:
        attempt.lock.release()
    # Outside the handler: do not chain arbitrary transport diagnostics.
    raise Stopped("incomplete GitHub operation; reconcile before retry")
