"""Offline checks of the native instructions, not a runtime authorization test."""

import re
import unittest
from pathlib import Path

NATIVE = Path(__file__).resolve().parents[1] / "native"


def skill(role, name):
    return (NATIVE / role / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


class NativePlanningDocs(unittest.TestCase):
    def check_role(self, text, operations):
        names = set(re.findall(r"mcp__factory__(\w+)", text))
        self.assertEqual(
            names, {"status", "inspect_project", "read_design"} | operations
        )
        self.assertIsNone(re.search(r"\b(?:terminal|gh|write_file|read_file)\b", text))
        for token in ("cf-lab-a", "cf-lab-b", "Desktop", "confirmation", "15 min"):
            self.assertIn(token, text)

    def test_architect_separates_publication_from_planning_approval(self):
        text = skill("product-architect", "to-spec")
        self.check_role(text, {"save_design", "publish_design", "approve_design"})
        self.assertNotIn("publish_issues", text)
        self.assertNotIn("new_repository", text)
        steps = [
            "save_design(repository, title, summary, documents, branch=branch, base=commit)",
            "publish_design(repository, revision)",
            "approve_design(repository, revision, confirm=false)",
            "approve_design(repository, revision, confirm=true)",
            "approved_for_plan=true",
            "approved_commit",
        ]
        positions = [text.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))

    def test_lead_uses_saved_plan_and_separate_desktop_plugin(self):
        for name in ("cf-flow", "to-tickets"):
            with self.subTest(skill=name):
                text = skill("technical-lead", name)
                self.check_role(text, {"plan_tasks", "read_plan", "preview_issues"})
                for token in (
                    "approved_for_plan=true",
                    "approved_commit",
                    "plugin",
                    "reconcile_required",
                    "started=false",
                ):
                    self.assertIn(token, text)
                self.assertNotIn("session_id=", text)
                steps = [
                    "plan_tasks(repository, revision, commit, breakdown, tasks)",
                    "read_plan(repository, revision, plan_id)",
                    "preview_issues(repository, revision, plan_id)",
                    "confirmation",
                    "`publish_issues(repository, revision, plan_id)`",
                    "mcp__factory__preview_issues",
                ]
                for step in steps:
                    _, found, text = text.partition(step)
                    self.assertTrue(found, f"missing or out of order: {step}")

    def test_readme_limits_native_planning_to_the_lab(self):
        text = (NATIVE / "README.md").read_text(encoding="utf-8")
        for token in (
            "MCP `factory`",
            "lucamarchiol/cf-lab-a",
            "lucamarchiol/cf-lab-b",
            "plugin `publish_issues`",
            "Desktop",
            "`preview_issues`",
            "`approve_design`",
            "`read_plan`",
        ):
            self.assertIn(token, text)
        self.assertNotIn("mcp__factory__publish_issues", text)
