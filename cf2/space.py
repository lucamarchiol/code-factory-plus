"""Bounded tar snapshots. Never extract a worker tar with extractall on the host."""

import io
import os
import re
import socket
import tarfile
import threading

LIMIT = 16 * 1024 * 1024


def name_ok(name):
    parts = name.removeprefix("./").split("/")
    bad = {
        ".git",
        ".github",
        ".hermes",
        ".ssh",
        ".env",
        ".gitmodules",
        ".gitattributes",
        ".gitconfig",
        ".npmrc",
        ".netrc",
    }
    if len(name) > 512 or any(
        x in ("", ".", "..")
        or x.casefold() in bad
        or x.lower().startswith(".env.")
        or ":" in x
        or x.endswith((" ", "."))
        or re.search(r"[\\\x00-\x1f]", x)
        for x in parts
    ):
        raise ValueError("reserved artifact")
    return "/".join(parts)


def pack(root):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as t:
        for p in sorted(root.rglob("*")):
            if p.is_symlink():
                raise ValueError("link")
            if p.is_dir():
                continue
            name = name_ok(p.relative_to(root).as_posix())
            if not p.is_file() or p.stat().st_size + out.tell() > LIMIT:
                raise ValueError("file")
            t.add(p, arcname=name, recursive=False)
    return out.getvalue()


def unpack(raw, dest):
    if len(raw) > LIMIT:
        raise ValueError("size")
    dest.mkdir()
    seen = set()
    size = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as t:
        for m in t:
            if m.isdir() and m.name in (".", "./"):
                continue
            path = name_ok(m.name)
            if m.isdir():
                continue
            size += m.size
            if (
                not m.isreg()
                or m.sparse
                or size > LIMIT
                or m.size < 0
                or path.casefold() in seen
                or len(seen) >= 2048
            ):
                raise ValueError("artifact")
            seen.add(path.casefold())
            p = dest / path
            p.parent.mkdir(parents=True, exist_ok=True)
            with os.fdopen(
                os.open(
                    p,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o700 if m.mode & 0o111 else 0o600,
                ),
                "wb",
            ) as f:
                f.write(t.extractfile(m).read())


class Pipe:
    def __init__(self, fd):
        self.sock = socket.socket(fileno=fd)
        self.sock.settimeout(55)
        self.stream = self.sock.makefile("rb")
        self.lock = threading.Lock()

    def send(self, op, data=b""):
        if len(data) > LIMIT:
            raise ValueError("size")
        with self.lock:
            self.sock.sendall(f"{op} {len(data)}\n".encode() + data)
            status, n = map(int, self.stream.readline(60).split())
            if not 0 <= n <= LIMIT:
                raise ValueError("framing")
            raw = self.stream.read(n)
            if len(raw) != n:
                raise EOFError("sandbox")
            return status, raw
