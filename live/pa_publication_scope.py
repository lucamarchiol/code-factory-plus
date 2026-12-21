"""Volatile bridge for an ALREADY presented native PA draft. No network, disk, MCP or model API.

Only trusted gateway-side code calls presented/revoke, after delivering the exact draft
in the given conversation. Losing this process loses all pending choices, never an authorization.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from threading import RLock
from time import monotonic


@dataclass(frozen=True)
class Review:
    session_id: str
    manifest: bytes
    documents: tuple  # immutable (old_bytes_or_None, new_bytes), in manifest order
    title: str
    body: str
    diff: str
    relevant: tuple
    work_digest: str
    concurrency: str

    def approved_shape(self):
        """The exact writer input of this review, not an authorization to use it."""
        from .document_writer import Approved

        fields = self.manifest.decode("utf-8").split("\0")
        if (
            fields[-1] != ""
            or fields[0] != "cf-docs-v1"
            or len(fields) != 8 + 7 * len(self.documents)
        ):
            raise ValueError("invalid review manifest")
        _, rid, repository, branch, base, t0, t1 = fields[:7]
        docs = tuple(
            (path, new)
            for path, (_, new) in zip(fields[7:-1:7], self.documents, strict=True)
        )
        return Approved(
            repository,
            int(rid),
            branch,
            base,
            t0,
            t1,
            sha256(self.manifest).hexdigest(),
            docs,
            self.title,
            self.body,
            self.relevant,
            self.work_digest,
        )


_lock = RLock()
_pending = {}
_TTL = 900


def _pa_home():
    from hermes_constants import get_hermes_home

    home = get_hermes_home().resolve()
    if (home.parent.name, home.name) != ("profiles", "product-architect"):
        raise ValueError("not a Product Architect authority")
    return home


def _prune():
    now = monotonic()
    for sid, entry in tuple(_pending.items()):
        if now >= entry.expires:
            del _pending[sid]


def presented(review, open_operation):
    """Register a pinned snapshot, not an assent. Same-session replacement invalidates the old lease.

    open_operation(Approved) must recheck the *external* policy/mandate at acquisition and
    at each call, provide the existing attributed Attempt and revoke the scoped grant on exit.
    No request/grant is opened here. One Python authority process must own this integration.
    """
    if (
        type(review) is not Review
        or type(review.manifest) is not bytes
        or type(review.documents) is not tuple
        or type(review.relevant) is not tuple
        or not all(
            type(pair) is tuple
            and len(pair) == 2
            and (pair[0] is None or type(pair[0]) is bytes)
            and type(pair[1]) is bytes
            for pair in review.documents
        )
        or not all(type(n) is int for n in review.relevant)
        or not callable(open_operation)
        or not all(
            type(x) is str
            for x in (
                review.session_id,
                review.title,
                review.body,
                review.diff,
                review.work_digest,
                review.concurrency,
            )
        )
        or not 0 < len(review.session_id) <= 256
    ):
        raise ValueError("invalid server-side handoff")
    size = len(review.manifest) + sum(
        len(x) for pair in review.documents for x in pair if x is not None
    )
    size += sum(
        len(x.encode())
        for x in (
            review.title,
            review.body,
            review.diff,
            review.concurrency,
            review.work_digest,
        )
    )
    if size > 256 * 1024 or len(review.relevant) > 1000:
        raise ValueError("oversize review")
    with _lock:
        _prune()
        address = (_pa_home(), review.session_id)
        if len(_pending) >= 32 and address not in _pending:
            raise RuntimeError("review capacity exceeded")
        _pending[address] = _Lease(address, review, open_operation)


def revoke(session_id):
    """Stop future calls, not an effect already in flight; never remote rollback."""
    with _lock:
        _pending.pop((_pa_home(), session_id), None)


class _Lease:
    def __init__(self, address, review, operation):
        self.address = address
        self.review, self._operation = review, operation
        self.expires = monotonic() + _TTL
        self.used = False
        self.key = sha256(review.manifest).hexdigest()

    def __getattr__(self, name):
        return getattr(self.review, name)

    def _active(self):
        if _pending.get(self.address) is not self or monotonic() >= self.expires:
            raise RuntimeError("review withdrawn, replaced or expired")

    @contextmanager
    def consume(self, proposal):
        with _lock:
            self._active()
            if self.used or self.review.approved_shape() != proposal:
                raise RuntimeError("consumed or invalid review")
            self.used = True
        try:
            with self._operation(proposal) as (request, attempt):

                def checked_request(*args):
                    # Serialize revocation with each external effect, not with the whole writer.
                    with _lock:
                        self._active()
                        return request(*args)

                with _lock:
                    self._active()
                yield checked_request, attempt
        finally:
            with _lock:
                if _pending.get(self.address) is self:
                    del _pending[self.address]


@contextmanager
def open_review(session_id, key):
    with _lock:
        _prune()
        item = _pending.get((_pa_home(), session_id))
        if item is None or item.used or (key is not None and key != item.key):
            raise ValueError("no matching live proposal")
    yield item
