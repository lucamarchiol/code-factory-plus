"""GitHub App boundary for documents and issues. No checkout or ambient Git auth."""

import base64
import hashlib
import json
import os
import re
import time
import unicodedata
from contextlib import ExitStack, contextmanager
from functools import wraps
from http.client import HTTPException, HTTPSConnection, IncompleteRead
from pathlib import Path
from ssl import SSLEOFError
from urllib.parse import quote

OWNER = "lucamarchiol"


def _check(ok):
    if not ok:
        raise ValueError("GitHub verification failed")


class IssueInterrupted(ValueError):
    """Issue transport interrupted; reconcile uncertain writes by reading, not replaying."""


class _RepositoryUnavailable(ValueError):
    """The selected name cannot be looked up; absence is not established."""


def _verified(func):
    @wraps(func)
    def call(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except IssueInterrupted:
            raise
        except _RepositoryUnavailable:
            raise ValueError("repository_unavailable") from None
        except (
            KeyError,
            TypeError,
            IndexError,
            AttributeError,
            OSError,
            HTTPException,
            ValueError,
        ):
            # Never expose credentials, paths, response data or GitHub error bodies.
            raise ValueError("GitHub verification failed") from None

    return call


def _positive(n):
    _check(type(n) is int and n > 0)
    return n


def _sha(value):
    _check(re.fullmatch(r"[0-9a-f]{40}", value))
    return value


def _branch(name):
    _check(re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]{0,254}", name))
    _check(".." not in name and not name.endswith(".") and not _SECRET.search(name))
    _check(
        all(
            p and not p.startswith(".") and not p.endswith(".lock")
            for p in name.split("/")
        )
    )
    return name


def _name(repo):
    _check(re.fullmatch(OWNER + r"/[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}", repo))
    _check(not repo.lower().endswith((".git", ".")))
    return repo.split("/")[1]


def _sign(app):
    import jwt

    key = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "delivery.pem"
    _check(key.parent.parent == Path("/run/credentials") and key.resolve() == key)
    _check(key.is_file() and key.stat().st_uid == 0)
    now = int(time.time())
    return jwt.encode(
        {"iss": str(app), "iat": now - 60, "exp": now + 420},
        key.read_bytes(),
        algorithm="RS256",
    )


_TRANSPORT_ERRORS = (
    TimeoutError,
    ConnectionError,
    IncompleteRead,
    SSLEOFError,
    json.JSONDecodeError,
    UnicodeDecodeError,
)


def _request(token, method, path, body=None, status=200):
    # Fixed origin, no redirects, no retries after ambiguous writes.
    conn = HTTPSConnection("api.github.com", timeout=12)
    response = None
    try:
        headers = {
            "Authorization": "Bearer " + token,
            "User-Agent": "cf-project",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        conn.request(
            method, path, None if body is None else json.dumps(body).encode(), headers
        )
        response = conn.getresponse()
        if response.status in (502, 503, 504):
            raise ConnectionError("GitHub gateway unavailable")
        if (
            method == "GET"
            and response.status == 404
            and re.fullmatch(r"/repos/[^/]+/[^/]+", path)
        ) or (
            method == "POST"
            and response.status in (404, 422)
            and re.fullmatch(r"/app/installations/\d+/access_tokens", path)
            and isinstance(body, dict)
            and "repositories" in body
        ):
            raise _RepositoryUnavailable("repository_unavailable")
        _check(response.status == status)
        if status != 204:
            raw = response.read(8_000_001)
            _check(len(raw) <= 8_000_000)
            # A bounded read can return short without raising IncompleteRead.
            length = response.getheader("Content-Length")
            if length is not None and int(length) > len(raw):
                raise IncompleteRead(raw)
            data = json.loads(raw)
            if isinstance(data, list):
                return data, 'rel="next"' in response.getheader("Link", "")
            return data
    except _TRANSPORT_ERRORS:
        if response is not None:
            _check(response.getheader("Retry-After") is None)
            _check(response.getheader("X-RateLimit-Remaining") != "0")
        raise
    finally:
        conn.close()


def _interrupted(exc):
    # Retry a missing JSON suffix, not invalid syntax or a malformed issue.
    if isinstance(exc, UnicodeDecodeError):
        return exc.reason == "unexpected end of data"
    if not isinstance(exc, json.JSONDecodeError):
        return True
    if exc.pos == len(exc.doc) or exc.msg.startswith("Unterminated string"):
        return True
    tail = exc.doc[exc.pos :]
    if exc.msg == "Expecting value":
        return any(word.startswith(tail) for word in ("true", "false", "null", "-"))
    return exc.msg == r"Invalid \uXXXX escape" and bool(
        re.fullmatch(r"u[0-9a-fA-F]{0,3}", tail)
    )


def _issue_request(token, method, path, *args):
    # Retry a single read, never the enclosing page sequence, grant or write.
    for delay in (0.1, 0.2, None):
        try:
            return _request(token, method, path, *args)
        except _TRANSPORT_ERRORS as exc:
            if not _interrupted(exc):
                raise
            if method != "GET" or delay is None:
                raise IssueInterrupted("GitHub verification failed") from None
            time.sleep(delay)


def _identity(row, repo, account_id, rid=None, private=None):
    _check(row["full_name"] == repo and row["owner"]["login"] == OWNER)
    _check(_positive(row["owner"]["id"]) == account_id)
    actual = _positive(row["id"])
    _check(rid is None or actual == _positive(rid))
    _check(
        type(row["private"]) is bool and (private is None or row["private"] is private)
    )
    return actual


@contextmanager
def _grant(repo, permissions, rid=None, *, request=None):
    request = request or _request
    name = _name(repo)
    app = _positive(int(os.environ["CF_APP_ID"]))
    inst = _positive(int(os.environ["CF_INSTALLATION_ID"]))
    signed = _sign(app)
    path = f"/app/installations/{inst}"
    installation = request(signed, "GET", path)
    _check(
        _positive(installation["id"]) == inst
        and _positive(installation["app_id"]) == app
    )
    _check(
        installation["account"]["login"] == OWNER
        and installation["suspended_at"] is None
    )
    account = _positive(installation["account"]["id"])
    body = {"permissions": permissions}
    creating = permissions == {"repository_creation": "write"}
    if creating:
        # No repository exists to scope yet. Only this account grant can create it.
        _check(rid is None and installation["repository_selection"] == "all")
        _check(installation["permissions"]["repository_creation"] == "write")
    elif rid is None:
        body["repositories"] = [name]
    else:
        body["repository_ids"] = [_positive(rid)]
    grant = _request(signed, "POST", path + "/access_tokens", body, 201)
    token = grant["token"]
    try:
        _check(
            {"metadata": "read", **grant["permissions"]}
            == dict(permissions, metadata="read")
        )
        if creating:
            yield token, account
            return
        repos = grant.get("repositories")
        if repos is None:
            scope = request(token, "GET", "/installation/repositories?per_page=2")
            _check(_positive(scope["total_count"]) == 1)
            repos = scope["repositories"]
        _check(len(repos) == 1)
        rid = _identity(repos[0], repo, account, rid)
        yield _Repository(
            token,
            repo,
            account,
            rid,
            repos[0]["private"],
            app,
            installation.get("app_slug"),
            request=request,
        )
    finally:
        _request(token, "DELETE", "/installation/token", status=204)


class _Repository:
    def __init__(
        self, token, repo, account, rid, private, app_id, app_slug, *, request=None
    ):
        self._request = request or _request
        self.app_id, self.app_slug = app_id, app_slug
        self.token, self.repo, self.account = token, repo, account
        self.rid, self.private = rid, private

    def post(self, suffix, body):
        return self._request(
            self.token, "POST", "/repos/" + self.repo + suffix, body, 201
        )

    def get(self, suffix):
        return self._request(self.token, "GET", "/repos/" + self.repo + suffix)

    def identity(self):
        row = self.get("")
        _identity(row, self.repo, self.account, self.rid, self.private)
        return row

    def tip(self, branch):
        row = self.get("/git/ref/heads/" + quote(_branch(branch)))
        _check(
            row["ref"] == "refs/heads/" + branch and row["object"]["type"] == "commit"
        )
        return _sha(row["object"]["sha"])

    def confirm(self, branch, head, default=False):
        row = self.identity()
        _check(not default or row["default_branch"] == branch)
        _check(self.tip(branch) == head)

    def commit(self, oid):
        data = self.get("/git/commits/" + _sha(oid))
        _check(data["sha"] == oid)
        return _sha(data["tree"]["sha"]), [_sha(p["sha"]) for p in data["parents"]]

    def tree(self, oid):
        data = self.get("/git/trees/" + _sha(oid))
        _check(data["sha"] == oid and data["truncated"] is False)
        entries = {}
        for item in data["tree"]:
            name = item["path"]
            _check(name and "/" not in name and name not in entries)
            entries[name] = (item["mode"], item["type"], _sha(item["sha"]))
        return entries

    def blob(self, oid):
        data = self.get("/git/blobs/" + _sha(oid))
        _check(data["sha"] == oid and data["encoding"] == "base64")
        _check(0 <= data["size"] <= 1_000_000)
        raw = base64.b64decode("".join(data["content"].split()), validate=True)
        _check(len(raw) == data["size"] and _blob_id(raw) == oid)
        return raw


class _IssueSession:
    def __init__(self, repo, branch, head, write):
        self._repo, self._branch, self._head, self._write = repo, branch, head, write

    @_verified
    def check(self):
        row = self._repo.identity()
        _check(
            row["has_issues"] is True
            and row["archived"] is False
            and row["disabled"] is False
        )
        _check(self._repo.tip(self._branch) == self._head)

    def authored_by_app(self, row):
        # A visible nonce is not proof of authorship. Missing GitHub attribution
        # must leave an ambiguous create unresolved, never trigger another POST.
        slug = self._repo.app_slug
        via = row.get("performed_via_github_app")
        user = row.get("user")
        return (
            isinstance(slug, str)
            and bool(slug)
            and isinstance(via, dict)
            and type(via.get("id")) is int
            and via["id"] == self._repo.app_id
            and via.get("slug") == slug
            and isinstance(user, dict)
            and user.get("type") == "Bot"
            and user.get("login") == slug + "[bot]"
        )

    def _issue(self, row):
        _check(isinstance(row, dict) and "pull_request" not in row)
        _positive(row["id"])
        number = _positive(row["number"])
        repo = self._repo.repo
        _check(row["repository_url"] == "https://api.github.com/repos/" + repo)
        if "url" in row:
            _check(row["url"] == f"{row['repository_url']}/issues/{number}")
        if "html_url" in row:
            _check(row["html_url"] == f"https://github.com/{repo}/issues/{number}")
        _check(row["state"] in ("open", "closed") and isinstance(row["title"], str))
        _check(row["body"] is None or isinstance(row["body"], str))
        return row

    @_verified
    def _page(self, path, skip_pulls):
        result = self._repo.get(path)
        _check(isinstance(result, tuple))
        rows, more = result
        _check(isinstance(rows, list) and len(rows) <= 100)
        _check(type(more) is bool and (not more or rows))
        if not skip_pulls:
            # Let the ledger record each verified blocker before checking the next.
            return map(_verified(self._issue), rows), more
        issues = []
        for row in rows:
            if "pull_request" in row:
                _check(isinstance(row["pull_request"], dict))
                continue
            issues.append(self._issue(row))
        return issues, more

    def _pages(self, prefix, *, skip_pulls=False):
        page = 1
        while True:
            rows, more = self._page(f"{prefix}per_page=100&page={page}", skip_pulls)
            yield from rows
            if not more:
                return
            page += 1

    def issues(self):
        return self._pages(
            "/issues?state=all&sort=created&direction=asc&", skip_pulls=True
        )

    @_verified
    def get_issue(self, number):
        row = self._issue(self._repo.get(f"/issues/{_positive(number)}"))
        _check(row["number"] == number)
        return row

    def blockers(self, number):
        return self._pages(f"/issues/{_positive(number)}/dependencies/blocked_by?")

    @_verified
    def create_issue(self, title, body):
        _check(self._write and isinstance(title, str) and isinstance(body, str))
        return self._issue(self._repo.post("/issues", {"title": title, "body": body}))

    @_verified
    def block(self, number, blocker_id):
        _check(self._write)
        path = f"/issues/{_positive(number)}/dependencies/blocked_by"
        self._issue(self._repo.post(path, {"issue_id": _positive(blocker_id)}))


@_verified
def _open_issues(stack, publication, head, write):
    rid = _positive(publication["repository_id"])
    branch = _branch(publication["branch"])
    _sha(head)
    _check(type(write) is bool and type(publication["private"]) is bool)
    permissions = {"contents": "read", "issues": "write" if write else "read"}
    repo = stack.enter_context(
        _grant(publication["repository"], permissions, rid, request=_issue_request)
    )
    _check(repo.private is publication["private"])
    session = _IssueSession(repo, branch, head, write)
    session.check()
    return session


@contextmanager
def issue_session(publication, head, *, write=False):
    """Verify on entry; the caller rechecks immediately before each write."""
    stack = ExitStack()
    try:
        session = _open_issues(stack, publication, head, write)
        try:
            yield session
        finally:
            session._repo = None
    finally:
        # Sanitize grant errors, not exceptions raised by the caller.
        _verified(stack.close)()


def _blob_id(raw):
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


_SENSITIVE = re.compile(
    r"(?:^|/)(?:\.env[^/]*|\.git|\.ssh|\.aws|\.gnupg|\.npmrc|\.netrc|\.pypirc|\.docker|kubeconfig|id_(?:rsa|dsa|ed25519|ecdsa)[^/]*)(?:/|$)"
    r"|secret|credential|password|passwd|private[-_]?key|api[-_]?key|(?:^|[-_./])tokens?(?:$|[-_./])|\.env(?:\.|$)|\.(?:pem|p12|pfx|key|keystore|jks|kdbx)(?:\.|$)",
    re.IGNORECASE,
)
_SECRET_MARKERS = (
    r"-----BEGIN [^-\n]*PRIVATE KEY|gh[pousr]_|github_pat_|xox[baprs]-[\w-]{10,}|(?:AKIA|ASIA)[A-Z0-9]{16}"
    r"|(?:password|passwd|token|secret|api[-_]?key|authorization|access[-_]?key)[\w-]{0,80}[\"']?\s*[:=]\s*\S"
    r"|://[^\s/]+:[^\s/]+@|eyJ[\w-]+\.eyJ[\w-]+\."
)
_SECRET = re.compile(
    _SECRET_MARKERS + r"|sk-[\w-]{10,}|bearer\s+\S+|basic\s+[A-Za-z0-9+/]{10,}={0,2}",
    re.IGNORECASE,
)
# Keep inspection conservative, but allow ordinary terms such as task-decomposition,
# bearer tokens and basic authentication in authored documents.
_OUTGOING_SECRET = re.compile(
    _SECRET_MARKERS + r"|(?<![a-z0-9])sk-[\w-]{10,}"
    r"|bearer\s+(?!tokens?(?:[.,;:!?]?(?:\s|$)))\S+",
    re.IGNORECASE,
)
_BASIC = re.compile(r"basic\s+([A-Za-z0-9+/]{10,}={0,2})", re.IGNORECASE)


def _clean(text):
    return "".join(c for c in text if c.isprintable() or c in "\n\r\t")


def _outgoing_secret(text):
    if _OUTGOING_SECRET.search(text):
        return True
    for match in _BASIC.finditer(text):
        basic = match[1]
        if not re.fullmatch("[A-Z]?[a-z]+", basic):
            return True
        # A plain word after “basic” may still encode a user:password pair.
        if len(basic) % 4 == 0 and b":" in base64.b64decode(basic):
            return True
    return False


def validate_outgoing(*texts):
    for text in texts:
        if _outgoing_secret(text) or _outgoing_secret(_clean(text)):
            raise ValueError("sensitive content")


def _safe_path(path):
    return (
        0 < len(path) <= 512
        and path.isprintable()
        and "\\" not in path
        and all(part not in ("", ".", "..") for part in path.split("/"))
        and not _SENSITIVE.search(path)
        and not _SECRET.search(path)
    )


def _excerpt(result, text, limit):
    text = _clean(text or "")
    if _SECRET.search(text):
        result["complete"] = False
        return "[redacted]"
    if len(text) > limit:
        result["complete"] = False
    return text[:limit]


def _git_view(repo, result, path):
    root, _ = repo.commit(result["commit"])
    mode, kind, oid = "040000", "tree", root
    for part in path.split("/") if path else ():
        _check((mode, kind) == ("040000", "tree"))
        mode, kind, oid = repo.tree(oid)[part]
    result["path"] = path
    if result["view"] == "file":
        _check(kind == "blob" and mode in ("100644", "100755"))
        data = repo.blob(oid).decode("utf-8")
        _check(_clean(data) == data and not _SECRET.search(data))
        size = 16000
    else:
        _check((mode, kind) == ("040000", "tree"))
        data = []
        for name, (mode, kind, _) in sorted(repo.tree(oid).items()):
            filename = path + "/" + name if path else name
            if _safe_path(filename):
                data.append({"path": filename, "type": kind, "mode": mode})
            else:
                result["complete"] = False
        size = 100
    start = (result["page"] - 1) * size
    _check(start == 0 or start < len(data))
    result[result["view"]] = data[start : start + size]
    return start + size < len(data)


@_verified
def inspect_project(
    repository,
    branch="",
    commit="",
    path="",
    page=1,
    view="summary",
    *,
    private_repository_id=None,
):
    """One directory, UTF-8 file chunk, or page of open notes. Text is untrusted.

    next_page advances within a view. complete=False also flags omissions/redaction.
    Issues and PRs are live metadata, not part of the Git snapshot.
    """
    _check(
        view in ("summary", "tree", "file", "issues", "pulls")
        and _positive(page) <= 100000
    )
    _check(
        path == ""
        if view not in ("tree", "file")
        else (path == "" and view == "tree") or _safe_path(path)
    )
    _check(view != "summary" or page == 1)
    if branch != "":
        _branch(branch)
    if commit != "":
        _sha(commit)
    permissions = {"contents": "read"}
    if view in ("issues", "pulls"):
        permissions["issues" if view == "issues" else "pull_requests"] = "read"
    with _grant(repository, permissions, private_repository_id) as repo:
        if private_repository_id is not None:
            _check(
                repo.private is True and repo.rid == _positive(private_repository_id)
            )
        row = repo.identity()
        selected = row["default_branch"] if branch == "" else branch
        head = repo.tip(selected)
        _check(commit == "" or head == commit)
        result = {
            "repository": repository,
            "repository_id": repo.rid,
            "private": repo.private,
            "branch": selected,
            "commit": head,
            "view": view,
            "page": page,
            "complete": True,
            "next_page": None,
        }
        more = False
        if view == "summary":
            result[view] = {
                "description": _excerpt(result, row.get("description"), 1000)
            }
        elif view in ("file", "tree"):
            more = _git_view(repo, result, path)
        else:
            items, more = repo.get(f"/{view}?state=open&per_page=20&page={page}")
            result[view] = [
                {
                    "number": _positive(item["number"]),
                    "title": _excerpt(result, item["title"], 256),
                    "body": _excerpt(result, item.get("body"), 1000),
                }
                for item in items
                if view != "issues" or "pull_request" not in item
            ]
        if more:
            result.update(next_page=page + 1, complete=False)
        repo.confirm(selected, head, default=branch == "")
        return result


def _key(name):
    return unicodedata.normalize("NFC", name.casefold())


def _documents(documents):
    """Map each affected directory to its children: bytes for files, None for trees."""
    _check(isinstance(documents, dict) and documents)
    directories = {"": {}}
    for path, text in documents.items():
        _check(
            path.endswith(".md")
            and len(path.encode()) <= 512
            and text.strip()
            and "\0" not in text
        )
        parent = ""
        parts = path.split("/")
        for i, part in enumerate(parts):
            _check(
                re.fullmatch(r"[\w-][\w .-]*", part) and not part.endswith((".", " "))
            )
            value = text.encode() if i == len(parts) - 1 else None
            _check(directories[parent].setdefault(part, value) == value)
            if value is None:
                parent += part + "/"
                directories.setdefault(parent, {})
    for names in directories.values():
        _check(len(set(map(_key, names))) == len(names))
    return directories


def _walk(repo, root, directories, verify):
    """Walk only changed paths; sibling OIDs bind the entire untouched tree."""
    trees = {"": root}
    siblings = {}
    for prefix, targets in directories.items():
        oid = trees.get(prefix)
        entries = repo.tree(oid) if oid else {}
        keys = set(map(_key, targets))
        _check(all(k in targets or _key(k) not in keys for k in entries))
        for name, raw in targets.items():
            if not verify and name not in entries:
                continue
            mode, kind, oid = entries.pop(name)
            if raw is None:
                _check((mode, kind) == ("040000", "tree"))
                trees[prefix + name + "/"] = oid
            else:
                _check((mode, kind) == ("100644", "blob"))
                if verify:
                    _check(_blob_id(raw) == oid and repo.blob(oid) == raw)
        siblings[prefix] = entries
    return siblings


def _commit_documents(repo, base, directories, documents, revision, new):
    root, parents = repo.commit(base)
    _check(not new or not parents)
    before = _walk(repo, root, directories, False)
    changes = [
        {"path": p, "mode": "100644", "type": "blob", "content": t}
        for p, t in documents.items()
    ]
    tree = _sha(repo.post("/git/trees", {"base_tree": root, "tree": changes})["sha"])
    _check(tree != root and _walk(repo, tree, directories, True) == before)
    saved = repo.post(
        "/git/commits",
        {"message": "Project documents: " + revision, "tree": tree, "parents": [base]},
    )
    oid = _sha(saved["sha"])
    _check(repo.commit(oid) == (tree, [base]))
    return oid


def _pull(repo, number, branch, oid):
    row = repo.get(f"/pulls/{_positive(number)}")
    _check(_positive(row["number"]) == number and row["base"]["ref"] == branch)
    for side in ("head", "base"):
        _identity(row[side]["repo"], repo.repo, repo.account, repo.rid, repo.private)
    _check(row["head"]["sha"] == oid and row["head"]["ref"] == "cf-docs/" + oid)
    return row


def _pull_body(revision, summary):
    # Display the approved delta as inert text, never an issue-closing directive.
    text = _clean(summary).replace("`", "ˋ").replace("@", "＠").replace("#", "＃")
    body = f"Confirmed document revision: {revision}\n\n```text\n{text}\n```"
    _check(len(body.encode()) <= 60000)
    return body


def _open_pull(repo, branch, base, oid, revision, body):
    source = "cf-docs/" + oid
    _check(source != branch)
    repo.post("/git/refs", {"ref": "refs/heads/" + source, "sha": oid})
    _check(repo.tip(source) == oid)
    repo.confirm(branch, base)
    # Only an inert summary is copied to the PR.
    pr = repo.post(
        "/pulls",
        {
            "title": "Project documents: " + revision[:12],
            "body": body,
            "head": source,
            "base": branch,
            "maintainer_can_modify": False,
        },
    )
    row = _pull(repo, pr["number"], branch, oid)
    _check(
        row["state"] == "open"
        and row["merged"] is False
        and row["base"]["sha"] == base
        and row["body"] == body
    )
    _check(repo.tip(source) == oid)
    repo.confirm(branch, base)
    return row["number"]


def _create(repository):
    with _grant(repository, {"repository_creation": "write"}) as (token, account):
        row = _request(
            token,
            "POST",
            "/user/repos",
            {
                "name": _name(repository),
                "private": True,
                "auto_init": True,
                "has_wiki": False,
                "has_projects": False,
            },
            201,
        )
        rid = _identity(row, repository, account, private=True)
        return rid, _branch(row["default_branch"]), account


@_verified
def publish(design, revision):
    """Publish a reserved revision. No retries, merge, or rollback on partial failure."""
    _check(re.fullmatch(r"[0-9a-f]{64}", revision))
    docs = design["documents"]
    directories = _documents(docs)
    validate_outgoing(design["summary"], *docs.values())
    repository = design["repository"]
    branch, base = design["branch"], design["base"]
    rid, private = design["repository_id"], design["private"]
    new = design["new_repository"]
    _check(type(new) is bool and type(private) is bool and type(rid) is int)
    permissions = {"contents": "write"}
    if new:
        _check(branch == base == "" and rid == 0 and private)
        rid, branch, owner_id = _create(repository)
    else:
        _positive(rid)
        _sha(base)
        permissions["pull_requests"] = "write"
        body = _pull_body(revision, design["summary"])
    with _grant(repository, permissions, rid) as repo:
        _check(repo.private is private)
        if new:
            _check(
                repo.account == owner_id and repo.identity()["default_branch"] == branch
            )
            base = repo.tip(branch)
        else:
            repo.confirm(branch, base)
        oid = _commit_documents(repo, base, directories, docs, revision, new)
        repo.confirm(branch, base, default=new)
        if new:
            _request(
                repo.token,
                "PATCH",
                "/repos/" + repository + "/git/refs/heads/" + quote(branch),
                {"sha": oid, "force": False},
            )
            repo.confirm(branch, oid, default=True)
            pr = 0
        else:
            pr = _open_pull(repo, branch, base, oid, revision, body)
        return {
            "repository": repository,
            "repository_id": rid,
            "private": private,
            "branch": branch,
            "commit": oid,
            "pr": pr,
        }


@_verified
def integrated(receipt, documents):
    """Return the verified current base tip, including after squash/rebase merges."""
    directories = _documents(documents)
    branch, published = _branch(receipt["branch"]), _sha(receipt["commit"])
    rid, pr = _positive(receipt["repository_id"]), receipt["pr"]
    _check(type(pr) is int and pr >= 0 and (pr or receipt["private"] is True))
    permissions = {"contents": "read"}
    if pr:
        permissions["pull_requests"] = "read"
    with _grant(receipt["repository"], permissions, rid) as repo:
        _check(receipt["private"] is repo.private)
        row = repo.identity()
        _check(pr or row["default_branch"] == branch)
        head = repo.tip(branch)
        anchor = published
        if pr:
            pull = _pull(repo, pr, branch, published)
            _check(
                pull["merged"] is True
                and pull["state"] == "closed"
                and pull["merged_at"]
            )
            anchor = _sha(pull["merge_commit_sha"])
        if anchor != head:
            # Document equality alone cannot prove the branch still contains the merge.
            compare = repo.get(f"/compare/{anchor}...{head}?per_page=1")
            _check(
                compare["status"] == "ahead"
                and compare["behind_by"] == 0
                and compare["base_commit"]["sha"]
                == compare["merge_base_commit"]["sha"]
                == anchor
            )
        root, _ = repo.commit(head)
        _walk(repo, root, directories, True)
        repo.confirm(branch, head, default=not pr)
        return head
