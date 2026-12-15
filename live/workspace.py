"""Import exactly the approved commit. Only the trusted side holds Git control files."""

import re
import tempfile

from cf2 import space
from cf2.repository import Repo
from cf2.worker import require


class Candidate(Repo):
    def __init__(self, dir, card):
        require(re.fullmatch("t_[a-f0-9]{8}", card), "task")
        self.dir = dir
        self.gitdir = dir / "repo.git"
        self.ref = "refs/heads/cf2/" + card

    def prepare(self, src, branch, sha):
        require(
            src.resolve() == src and src.is_dir() and re.fullmatch("[a-f0-9]{40}", sha),
            "source",
        )
        if not self.gitdir.exists():
            self.git("init", "-q", "--bare")
            self.git(
                "fetch",
                "-q",
                "--no-tags",
                str(src),
                "refs/heads/" + branch + ":refs/heads/" + branch,
            )
            require(self.git("rev-parse", "refs/heads/" + branch) == sha, "base moved")
            self.git("update-ref", self.ref, sha, "0" * 40)
        require(
            self.git("rev-parse", "refs/heads/" + branch) == sha
            and not self.git("remote"),
            "base",
        )
        self.git("merge-base", "--is-ancestor", sha, self.ref)

    def load(self, pipe, head):
        require(self.git("rev-parse", self.ref) == head, "head moved")
        tree = self.git("ls-tree", "-rlz", head, raw=True).decode().split("\0")[:-1]
        total = 0
        for line in tree:
            meta, path = line.split("\t", 1)
            if path.startswith(".github/"):
                continue
            space.name_ok(path)
            mode, kind, _, size = meta.split()
            require(
                mode in ("100644", "100755") and kind == "blob", "unsupported entry"
            )
            total += int(size)
        require(len(tree) <= 2048 and total < space.LIMIT, "source cap")
        snapshot = self.git(
            "archive", "--format=tar", head, "--", ".", ":(exclude).github", raw=True
        )
        require(pipe.send("load", snapshot)[0] == 0, "checkout")

    def capture(self, pipe, old, run):
        code, raw = pipe.send("save")
        require(code == 0, "snapshot")
        with tempfile.TemporaryDirectory(dir=self.dir) as tmp:
            from pathlib import Path

            src = Path(tmp) / "files"
            space.unpack(raw, src)
            env = {"GIT_INDEX_FILE": tmp + "/index", "GIT_WORK_TREE": str(src)}
            self.git("add", "--force", "--all", "--", str(src), env=env)
            if self.git("ls-tree", old, "--", ".github"):
                self.git("read-tree", "--prefix=.github/", old + ":.github", env=env)
            tree = self.git("write-tree", env=env)
            paths = (
                self.git(
                    "diff", "--name-only", "--no-renames", "-z", old, tree, raw=True
                )
                .decode()
                .split("\0")[:-1]
            )
            require(
                paths
                and not any(
                    p.casefold().startswith(
                        (
                            ".github/",
                            "codefactorydata/",
                            "readme.md",
                            "agents.md",
                            "docs/shared/",
                            "docs/spec.md",
                        )
                    )
                    for p in paths
                ),
                "protected or empty",
            )
            commit = self.git(
                "commit-tree",
                tree,
                "-p",
                old,
                "-m",
                f"Factory 2.0 candidate {self.ref} run {run}",
                env={
                    "GIT_AUTHOR_NAME": "CF2 Coder",
                    "GIT_COMMITTER_NAME": "CF2 integration",
                },
            )
            self.git("update-ref", self.ref, commit, old)
            require(self.git("rev-parse", self.ref) == commit, "receipt")
            return commit
