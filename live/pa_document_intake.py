"""Server-only PA intake. No tool, generic transcript reader, credential or writer.

The trusted gateway retains Source from the authenticated current PA conversation,
its source event and the repository/document mandate; none are worker arguments.
The worker supplies ONLY bounded manifest bytes and {title, body} data. Transport
framing (e.g. strict base64 for binary) is the caller's responsibility. The store
must belong to the gateway and must not be writable by the worker. Hermes inline
framing proves byte occurrence in that user message, not uploader identity/intent.

get(absolute_api_path) is an injected READ-ONLY, repository-ID-scoped capability,
not gh, an ambient token or a URL supplied by the worker. Return GitHub objects;
for list endpoints return (rows, has_next), as in document_writer._Api. A nonempty
inventory needs the server's independent conflict assessment of this exact proposal
(see Work); missing evidence blocks, never substitutes a worker assessment.

Wire receive_proposal to the authenticated worker-result handler IN the gateway
which owns pa_publication_scope. Serialize this delivery turn against withdrawals,
replacement and chat closure; drop stale worker completions. deliver(Review) must
synchronously render the ENTIRE immutable proposal as inert data to Review.session_id
and acknowledge delivery, not approval. open_operation is the existing server scope
factory for the later consent command, never called here. These are integration
requirements, not installed handlers. No artifact source for unattached drafts.
"""

import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass

from . import document_writer as writer
from . import pa_publication_scope as scope
from .project_github import _blob_id

_LIMIT = 256 * 1024  # complete Review budget, shared with the consent bridge
_MESSAGE_LIMIT = 2 * 1024 * 1024
_SEPARATOR = b"\n--- Attached Context ---\n"
_HEADER = re.compile(
    "📄 ".encode() + rb"([^/\\\r\n]{1,512}) \([0-9]{1,10} tokens\)\n```markdown\n"
)


class IntakeError(ValueError):
    """Safe to report without any private row, worker field or upstream response."""


@dataclass(frozen=True)
class Source:
    session_id: str
    message_id: int
    repository: str
    repository_id: int
    attachments: tuple  # (mandated destination, exact inline attachment basename) pairs


@dataclass(frozen=True)
class Work:
    """Server-only verdict. Digest as in document_writer._inventory; no unresolved conflict.

    The assessor must review relevant issue/PR discussions and scope, and stop on
    unresolved overlap. Its human-readable summary is not inferred from a hash.
    Bind to repository, trees and paths via the exact manifest key. The intake
    independently repeats the canonical GitHub GET inventory with these numbers.
    """

    manifest_key: str
    relevant: tuple
    work_digest: str
    summary: str


def _check(ok):
    if not ok:
        raise ValueError("invalid intake")


def _message(source):
    home = scope._pa_home()  # fixed active Hermes profile, never supplied on the wire
    path = home / "state.db"
    _check(path.resolve(strict=True) == path and path.is_file())
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(
            "SELECT CAST(content AS BLOB) FROM messages "
            "WHERE session_id=? AND id=? AND role='user' AND typeof(content)='text' "
            "AND length(CAST(content AS BLOB)) <= ? LIMIT 2",
            (source.session_id, source.message_id, _MESSAGE_LIMIT),
        ).fetchall()
    _check(len(rows) == 1)
    return rows[0][0]


def _attachments(message, named_rows):
    _, marker, tail = message.partition(_SEPARATOR)
    _check(marker)
    found = {}
    pos = 0
    while pos < len(tail):
        if tail[pos] == 10:  # blank lines between Hermes blocks only
            pos += 1
            continue
        header = _HEADER.match(tail, pos)
        if header is None:
            raise ValueError("invalid attachment frame")
        name = header[1].decode("utf-8")
        _check(name not in found and name in named_rows)
        path, _, _, _, oid, size, sha = named_rows[name]
        start = header.end()
        end = start + int(size)
        _check(tail.startswith(b"\n```", end))
        raw = tail[
            start:end
        ]  # exact byte count; embedded fences/CRLF are document data
        # A worker-supplied length must not swallow a second Hermes record.
        # An original quoting this exact header at line start is ambiguous: stop.
        _check(
            not any(
                m.start() == 0 or raw[m.start() - 1] == 10
                for m in _HEADER.finditer(raw)
            )
        )
        _check(writer.digest(raw) == sha and _blob_id(raw) == oid)
        writer._document(path, raw)
        found[name] = raw
        pos = end + 4
        _check(pos == len(tail) or tail[pos : pos + 1] == b"\n")
    _check(found.keys() == named_rows.keys())
    return found


def _diff(path, old, new):
    # Full-context replacement rendering, not the worker's patch and not Git's
    # minimal hunk selection. Preserve CR, blank lines and missing final LF.
    if old == new:
        return ""

    def lines(raw, prefix):
        if not raw:
            return []
        parts = raw.decode("utf-8").split("\n")
        result = [prefix + line + "\n" for line in parts[:-1]]
        if parts[-1]:
            result.append(prefix + parts[-1] + "\n\\ No newline at end of file\n")
        return result

    before, after = lines(old, "-"), lines(new, "+")
    headers = [
        f"diff -- {path}\n",
        "--- " + ("/dev/null" if old is None else "a/" + path) + "\n",
        "+++ b/" + path + "\n",
        f"@@ -{int(bool(before))},{len(before)} +{int(bool(after))},{len(after)} @@\n",
    ]
    return "".join(headers + before + after)


def _prepare(source, manifest, materials, get, work):
    _check(
        type(source) is Source
        and type(source.session_id) is str
        and 0 < len(source.session_id) <= 256
    )
    _check(type(source.message_id) is int and 0 < source.message_id < 2**63)
    _check(type(source.repository_id) is int and source.repository_id > 0)
    _check(type(source.attachments) is tuple and 0 < len(source.attachments) <= 1000)
    destinations = dict(source.attachments)
    _check(
        len(destinations) == len(set(destinations.values())) == len(source.attachments)
    )
    _check(
        type(manifest) is bytes
        and 0 < len(manifest) <= _LIMIT
        and manifest.endswith(b"\0")
    )
    _check(type(materials) is dict and materials.keys() == {"title", "body"})
    title, body = materials["title"], materials["body"]
    _check(
        type(title) is str
        and 0 < len(title) <= 256
        and title.strip()
        and type(body) is str
        and len(body) <= 60000
    )
    fields = manifest[:-1].decode("utf-8").split("\0")
    _check(
        fields[:4]
        == ["cf-docs-v1", str(source.repository_id), source.repository, "dev"]
    )
    _check(len(fields) == 7 + 7 * len(destinations))
    base, t0, t1 = fields[4:7]
    _check(t0 != t1)
    rows = [fields[i : i + 7] for i in range(7, len(fields), 7)]
    _check([r[0] for r in rows] == sorted(destinations, key=str.encode))
    for path, action, mode, old, new, size, sha in rows:
        _check(mode == "100644" and action in ("A", "M", "="))
        _check(old == "-" if action == "A" else re.fullmatch("[a-f0-9]{40}", old))
        _check(re.fullmatch("[a-f0-9]{40}", new) and re.fullmatch("[a-f0-9]{64}", sha))
        _check(re.fullmatch("0|[1-9][0-9]{0,5}", size))
    _check(sum(int(r[5]) for r in rows) <= _LIMIT)
    found = _attachments(_message(source), {destinations[r[0]]: r for r in rows})
    documents = tuple((path, found[destinations[path]]) for path, *_ in rows)
    key = writer.digest(manifest)
    if work is None:
        # _inventory must prove this exact empty inventory twice or we stop.
        work = Work(
            key,
            (),
            writer.digest(b"[]"),
            "Inventario verificato: nessuna issue e nessuna PR.",
        )
    _check(
        type(work) is Work and work.manifest_key == key and len(work.relevant) <= 1000
    )
    _check(
        type(work.summary) is str
        and work.summary.strip()
        and len(work.summary) <= _LIMIT
    )
    writer.validate_outgoing(work.summary)
    spec = writer.Approved(
        source.repository,
        source.repository_id,
        "dev",
        base,
        t0,
        t1,
        key,
        documents,
        title,
        body,
        work.relevant,
        work.work_digest,
    )
    writer._validate(
        spec
    )  # use the existing path, content and reference policy before any GET

    def read_only(method, path):
        _check(method == "GET")
        return get(path)

    api = writer._Api(spec, read_only)

    def state():
        api.identity()  # private ID/name/owner before reading any project contents
        _check(api.tip("dev") == base and api.commit(base)["tree"]["sha"] == t0)
        _check(writer._inventory(api) is None and api.head() is None)

    state()
    # This shared verifier rehashes the complete T0 tree, pins old OIDs to paths,
    # validates old blobs and recomputes T1 and canonical manifest key, read-only.
    _check(writer._verify_delta(spec, api))
    pairs, patches = [], []
    budget = len(manifest) + sum(
        len(x.encode()) for x in (title, body, work.summary, work.work_digest)
    )
    for row, (path, new) in zip(rows, documents):
        old = None if row[3] == "-" else writer._bytes(api, row[3])
        budget += len(old or b"") + len(new)
        _check(budget <= _LIMIT)
        if old is not None:
            writer._document(path, old)
        patch = _diff(path, old, new)
        budget += len(patch.encode())
        _check(budget <= _LIMIT)
        patches.append(patch)
        pairs.append((old, new))
    state()  # reject drift/collision during materialization; not a future write grant
    _check(api.tip("dev") == base)
    return scope.Review(
        source.session_id,
        manifest,
        tuple(pairs),
        title,
        body,
        "".join(patches),
        work.relevant,
        work.work_digest,
        work.summary,
    )


def prepare_review(source, manifest, materials, *, get, work=None):
    """Return a verified server Review, without presentation, registration or assent."""
    try:
        return _prepare(source, manifest, materials, get, work)
    except Exception:  # noqa: BLE001, S110 -- never expose SQL, transport or decoder diagnostics
        pass
    raise IntakeError(
        "Proposta non verificabile: servono originali allegati e riscontro server in sola lettura."
    )


def receive_proposal(
    source, manifest, materials, *, get, deliver, open_operation, work=None
):
    """Gateway handoff, in a current serialized PA delivery turn. Returns K, not an approval."""
    review = prepare_review(source, manifest, materials, get=get, work=work)
    try:
        _check(callable(open_operation) and callable(deliver))
        # If delivery succeeds but its acknowledgement is lost, the previous
        # proposal must not remain the default for this chat either.
        scope.revoke(review.session_id)
        _check(deliver(review) is True)
        scope.presented(review, open_operation)
        return writer.digest(review.manifest)
    except Exception:  # noqa: BLE001, S110 -- delivery errors may include source text
        pass
    raise IntakeError("Consegna della proposta non verificata; nessun nuovo consenso.")
