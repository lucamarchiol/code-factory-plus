"""Run from the factory root: python3 -B -m unittest discover -s tools."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check


class Access(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.catalog = self.root / "skills"
        shutil.copytree(
            check.ROOT / "profiles/coder/skills/cf-feature", self.catalog / "cf-feature"
        )
        lock = patch.dict(
            check.LOCK, {"coder": {"cf-feature": check.LOCK["coder"]["cf-feature"]}}
        )
        lock.start()
        self.addCleanup(lock.stop)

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
            self.assertFalse(check.allowed(role, "src/app.py", ""))

    def test_product_areas(self):
        for path in [
            "src/new.py",
            "tests/test_new.py",
            "app/migrations/001.py",
            "app/settings.py",
            "pyproject.toml",
            "uv.lock",
            "package.json",
            "package-lock.json",
            "frontend/src/new.ts",
        ]:
            self.assertTrue(check.allowed("coder", path, ""), path)

    def test_protected(self):
        doc = "docs/features/042-import.md"
        self.assertTrue(check.allowed("coder", doc, doc))
        for path in [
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
            "infra/prod.tf",
            "deploy/release.sh",
            "ops/terraform/main.tf",
            "Jenkinsfile",
            ".gitlab-ci.yml",
            "README.md",
            "CONTRIBUTING.md",
            "api/docs/design.md",
            "CODEOWNERS",
            "src/AGENTS.md",
            "PROFILES/a",
            "src/.env.local",
            "secrets/token",
            "node_modules/a.js",
            ".venv/bin/python",
            "src/.GitHub/actions/a",
            "docs/features/../README.md",
            "docs/features/AGENTS.md",
            "scripts/deploy.sh",
            "Dockerfile.prod",
            ".npmrc",
            "app/key.pem",
            "ci/run.sh",
        ]:
            self.assertFalse(check.allowed("coder", path, doc), path)

    def test_runtime_catalog(self):
        category = self.catalog / "autonomous-ai-agents"
        category.mkdir()
        shutil.copytree(self.catalog / "cf-feature", category / "hermes-agent")
        check.LOCK["coder"]["hermes-agent"] = check.digest(category / "hermes-agent")
        check.catalog("coder", self.catalog)
        shutil.copytree(category / "hermes-agent", self.catalog / "hermes-agent")
        with self.assertRaises(ValueError):
            check.catalog("coder", self.catalog)

    def test_untrusted_metadata(self):
        (self.catalog / ".bundled_manifest").write_text("changed")
        with self.assertRaises(ValueError):
            check.catalog("coder", self.catalog)

    def test_no_role_can_release(self):
        expected = {
            "software-architect": {"read", "design_pr"},
            "orchestrator": {"read", "manage_issues", "planning_pr", "merge_dev"},
            "coder": {"read", "feature_pr"},
            "reviewer": {"read", "review_pr"},
            "orchestrator-assistant": {"snapshot_read"},
        }
        self.assertEqual(
            {name: set(info["github"]) for name, info in check.POLICY["roles"].items()},
            expected,
        )
        self.assertEqual(
            check.POLICY["mcp_filter"],
            {
                "tools": {"include": ["tavily_search", "tavily_extract"]},
                "sampling": {"enabled": False},
            },
        )

    def test_role_boundaries(self):
        self.assertEqual(set(check.POLICY["roles"]), set(check.LOCK))
        for role in check.LOCK:
            tools = check.tools_for(role)
            self.assertTrue({"web_search", "skills_list", "skill_view"} <= tools)
            self.assertFalse(
                tools
                & {
                    "skill_manage",
                    "delegate_task",
                    "browser_vault",
                    "memory",
                    "cronjob_manage",
                    "execute_code",
                    "manage_connections",
                }
            )
            self.assertEqual("kanban_complete" in tools, role == "reviewer")
            self.assertEqual("kanban_create" in tools, role == "orchestrator")
            self.assertEqual("kanban_request_review" in tools, role == "coder")
            self.assertEqual("kanban_request_changes" in tools, role == "reviewer")
            self.assertEqual(
                "write_file" in tools,
                role in {"coder", "orchestrator", "software-architect"},
            )
            self.assertEqual("computer_use" in tools, role in {"coder", "reviewer"})
            self.assertTrue(
                {"native_search", "api_search", "api_read"}
                <= set(check.POLICY["research"])
            )
            self.assertEqual(
                "merge_dev" in check.POLICY["roles"][role]["github"],
                role == "orchestrator",
            )
        self.assertFalse(
            check.tools_for("orchestrator-assistant")
            & {"terminal", "process_manage", "patch", "browser_exec", "kanban_comment"}
        )

    def test_surface_rejects_extra_missing_and_unknown(self):
        role = "coder"
        names = check.tools_for(role)
        check.surface(role, sorted(names))
        for invalid in [
            sorted(names | {"skill_manage"}),
            sorted(names - {"web_search"}),
            sorted(names | {"new_tool"}),
            [],
            None,
            sorted(names) + ["web_search"],
        ]:
            with self.assertRaises(ValueError):
                check.surface(role, invalid)

    def test_shared_documents(self):
        self.assertTrue(check.allowed("software-architect", "docs/SPEC.md", ""))
        self.assertFalse(check.allowed("orchestrator", "docs/SPEC.md", ""))
        self.assertTrue(check.allowed("orchestrator", "docs/ROADMAP.md", ""))

    def test_missing_skill(self):
        empty = self.root / "empty"
        empty.mkdir()
        with self.assertRaises(ValueError):
            check.catalog("coder", empty)

    def test_bad_revision(self):
        with self.assertRaises(ValueError):
            check.changes("coder", self.root, "dev", "HEAD", "")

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
            check.changes("coder", self.root, base, git("rev-parse", "HEAD"), "")
