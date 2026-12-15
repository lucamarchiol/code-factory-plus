"""Local Git object store. The sandbox never receives .git or a host mount."""

import subprocess as sp
import tempfile

from .space import unpack
from .worker import require


class Repo:
    def __init__(self, dir, issue):
        require(type(issue) is int and issue > 0, "issue")
        self.issue = issue
        self.ref = f"refs/heads/cf/{issue}"
        self.dir = dir
        self.gitdir = dir / "repo.git"

    def git(self, *args, raw=False, env=None):
        out = sp.check_output(
            ["git", "--git-dir=" + str(self.gitdir), *args],
            cwd=self.dir,
            timeout=25,
            env={
                "PATH": "/usr/bin:/bin",
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_AUTHOR_NAME": "CF2 Lab",
                "GIT_COMMITTER_NAME": "CF2 Lab",
                "GIT_AUTHOR_EMAIL": "lab@invalid.example",
                "GIT_COMMITTER_EMAIL": "lab@invalid.example",
                **(env or {}),
            },
        )
        return out if raw else out.decode().strip()

    def init(self, base, branch):
        require(not self.gitdir.exists(), "already initialized")
        self.git("init", "-q", "--bare", "-b", branch)
        commit = self.record(base, "refs/heads/" + branch, None, "Fixture")
        self.git("update-ref", self.ref, commit, "0" * 40)
        return commit

    def record(self, src, ref, old, message, *, note=None):
        with tempfile.TemporaryDirectory(dir=self.dir) as idx:
            env = {"GIT_INDEX_FILE": idx + "/index", "GIT_WORK_TREE": str(src)}
            self.git("add", "--all", "--force", "--", str(src), env=env)
            tree = self.git("write-tree", env=env)
            if old:
                require(
                    tree != self.git("rev-parse", old + "^{tree}"), "empty candidate"
                )
                paths = (
                    self.git(
                        "diff", "--name-only", "--no-renames", "-z", old, tree, raw=True
                    )
                    .decode()
                    .split("\0")[:-1]
                )
                if note is not None:
                    import hashlib

                    require(
                        paths == ["codefactorydata/errata.md"]
                        and self.git(
                            "diff", "--diff-filter=A", "--name-only", old, tree
                        )
                        == paths[0]
                        and hashlib.sha256(
                            self.git("show", tree + ":" + paths[0], raw=True)
                        ).hexdigest()
                        == note,
                        "erratum scope",
                    )
                else:
                    require(
                        all(
                            not x.startswith(
                                (
                                    "codefactorydata/",
                                    "AGENTS.md",
                                    "README.md",
                                    "docs/shared/",
                                )
                            )
                            for x in paths
                        ),
                        "protected change",
                    )
            commit = self.git(
                "commit-tree", tree, *(["-p", old] if old else []), "-m", message
            )
            self.git("update-ref", ref, commit, old or "0" * 40)
            require(self.git("rev-parse", ref) == commit, "readback")
            return commit

    def checkout_proof(self, branch, base, head):
        import hashlib

        require(
            self.git("rev-parse", "refs/heads/" + branch) == base
            and self.git("rev-parse", self.ref) == head,
            "checkout moved",
        )
        self.git("merge-base", "--is-ancestor", base, head)
        brief = hashlib.sha256(
            self.git("show", base + ":codefactorydata/brief.md", raw=True)
        ).hexdigest()
        require(
            self.git("rev-parse", base + ":codefactorydata/brief.md")
            == self.git("rev-parse", head + ":codefactorydata/brief.md"),
            "brief drift",
        )
        return f"Riscontro Git laboratorio: refs/heads/{branch} = {base}, antenato verificato di {self.ref} = {head}, brief SHA-256 {brief}. /work è la radice già estratta di questo HEAD, non contiene la directory di staging base/ né .git."

    def load(self, pipe, head):
        code, _ = pipe.send("load", self.git("archive", "--format=tar", head, raw=True))
        require(code == 0, "checkout")

    def accept(self, pipe, head, run):
        code, data = pipe.send("save")
        require(code == 0, "snapshot")
        folder = self.dir / ("candidate-" + str(run))
        unpack(data, folder)
        return self.record(
            folder, self.ref, head, f"Lab issue {self.issue}; run " + str(run)
        )
