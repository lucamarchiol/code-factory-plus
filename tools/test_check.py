"""Run from the factory root: python3 -B -m unittest discover -s tools."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import check


class Access(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.catalog = self.root / "skills"
        shutil.copytree(check.ROOT / "profiles/coder/skills", self.catalog)

    def test_exact_catalog(self):
        check.catalog("coder", self.catalog)
        with self.assertRaises(ValueError):
            check.catalog("reviewer", self.catalog)

    def test_changed_reference(self):
        (self.catalog / "cf-feature/references/style.md").write_text("changed")
        with self.assertRaises(ValueError):
            check.catalog("coder", self.catalog)

    def test_extra_skill(self):
        shutil.copytree(self.catalog / "cf-feature", self.catalog / "extra")
        with self.assertRaises(ValueError):
            check.catalog("coder", self.catalog)

    def test_symlink(self):
        (self.catalog / "link").symlink_to(self.catalog / "cf-feature")
        with self.assertRaises(ValueError):
            check.catalog("coder", self.catalog)

    def test_read_only_roles(self):
        for role in ["reviewer", "orchestrator-assistant"]:
            self.assertFalse(check.allowed(role, "src/app.py", {"src/app.py"}, ""))

    def test_feature(self):
        paths = {"src/app.py", "tests/test_app.py"}
        doc = "docs/features/042-import.md"
        for path in [*paths, doc]:
            self.assertTrue(check.allowed("coder", path, paths, doc))
        for path in [
            "src/other.py",
            "docs/features/043-other.md",
            "docs/SPEC.md",
            "AGENTS.md",
            "src/AGENTS.override.md",
            "src/SKILL.md",
            ".github/workflows/ci.yml",
            ".agents/skills/a/SKILL.md",
            ".tmp/log",
            ".worktrees/x/y",
            "src/../other",
            ".env",
        ]:
            self.assertFalse(
                check.allowed(
                    "coder",
                    path,
                    paths | ({path} if path != "src/other.py" else set()),
                    doc,
                ),
                path,
            )

    def test_shared_documents(self):
        self.assertTrue(check.allowed("software-architect", "docs/SPEC.md", set(), ""))
        self.assertFalse(check.allowed("orchestrator", "docs/SPEC.md", set(), ""))
        self.assertTrue(check.allowed("orchestrator", "docs/ROADMAP.md", set(), ""))

    def test_missing_skill(self):
        empty = self.root / "empty"
        empty.mkdir()
        with self.assertRaises(ValueError):
            check.catalog("coder", empty)

    def test_bad_revision(self):
        with self.assertRaises(ValueError):
            check.changes("coder", self.root, "dev", "HEAD", {"src/app.py"}, "")

    def test_real_git_diff_includes_rename_source(self):
        def git(*args):
            return subprocess.check_output(
                [
                    "git",
                    "-c",
                    "user.name=Test",
                    "-c",
                    "user.email=test@example.invalid",
                    "-c",
                    "commit.gpgsign=false",
                    "-c",
                    "core.hooksPath=/dev/null",
                    *args,
                ],
                cwd=self.root,
                text=True,
            ).strip()

        git("init", "-q")
        (self.root / "README.md").write_text("protected")
        git("add", "README.md")
        git("commit", "-qm", "base")
        base = git("rev-parse", "HEAD")
        git("mv", "README.md", "app.py")
        git("commit", "-qm", "rename")
        with self.assertRaises(ValueError):
            check.changes(
                "coder", self.root, base, git("rev-parse", "HEAD"), {"app.py"}, ""
            )
