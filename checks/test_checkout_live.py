import subprocess as sp
import tempfile
import unittest
from pathlib import Path

from cf2 import space
from live.workspace import Candidate


class Transport:
    def __init__(self, dir):
        self.root = dir

    def send(self, op, data=None):
        if op == "load":
            space.unpack(data, self.root)
            return 0, b""
        if op == "save":
            return 0, space.pack(self.root)
        raise ValueError(op)


class Checkout(unittest.TestCase):
    def test_existing_tree_and_controls(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            src = p / "src"
            src.mkdir()
            (src / ".github").mkdir()
            (src / ".github/workflow").write_text("keep")
            (src / "README.md").write_text("team")
            (src / "main").write_text("old")

            def git(*args):
                return sp.check_output(["git", *args], cwd=src).decode().strip()

            git("init", "-q", "-b", "release")
            git("add", ".")
            git(
                "-c",
                "user.name=Local",
                "-c",
                "user.email=test@example.invalid",
                "commit",
                "-qm",
                "initial",
            )
            head = git("rev-parse", "HEAD")
            work = p / "new"
            work.mkdir()
            cand = Candidate(work, "t_1234abcd")
            cand.prepare(src, "release", head)
            pipe = Transport(p / "space")
            cand.load(pipe, head)
            self.assertFalse((pipe.root / ".github").exists())
            (pipe.root / "main").write_text("new")
            tip = cand.capture(pipe, head, 9)
            self.assertEqual(cand.git("diff", "--name-only", head, tip), "main")
            self.assertEqual(git("rev-parse", "HEAD"), head)
            (pipe.root / "README.md").write_text("no")
            with self.assertRaises(ValueError):
                cand.capture(pipe, tip, 11)
