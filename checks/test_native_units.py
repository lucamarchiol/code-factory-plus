"""Lab preview: no extra executor, keys in the broker only, two scoped profiles."""

import unittest
from pathlib import Path

from live import planning_profile as profile


class Units(unittest.TestCase):
    def test_isolated(self):
        root = Path(__file__).resolve().parents[1] / "native/planning"
        for name, mode in [
            ("cf-planning", "native-writer"),
            ("cf-consent", "native-reader"),
        ]:
            sock = (root / (name + ".socket")).read_text()
            self.assertIn(f"ListenStream=/run/{name}.sock\n", sock)
            self.assertIn("SocketGroup=cf\n", sock)
            self.assertIn("SocketMode=0660", sock)
            text = (root / (name + "@.service")).read_text()
            self.assertIn(f"/opt/cf/planning/live/private_create.py {mode}\n", text)
            self.assertIn("NoNewPrivileges=yes", text)
            self.assertNotIn("code-factory-v2", text)
            if mode == "native-writer":
                for rule in (
                    "DynamicUser=yes",
                    "StateDirectory=cf-planning",
                    "ProtectHome=yes",
                    "CF_PLANNING_WRITES=0",
                    "LoadCredential=delivery.pem:",
                ):
                    self.assertIn(rule, text)
            else:
                self.assertIn("PrivateNetwork=yes", text)
                self.assertIn("ProtectHome=read-only", text)
                self.assertNotIn("Credential", text)

    def test_config(self):
        before = {
            "agent": {
                "disabled_toolsets": [
                    "kanban",
                    "terminal",
                    "file",
                    "code_execution",
                    "delegation",
                    "connections",
                ]
            },
            "platform_toolsets": {
                "cli": ["skills", "clarify"],
                "acp": ["skills", "clarify"],
            },
            "kanban": {"dispatch_in_gateway": False},
        }
        for role in ("technical-lead", "product-architect"):
            after = profile.native_config(role, before, "/bin/python", "f" * 40)
            self.assertNotIn("mcp_servers", before)
            server = after["mcp_servers"]["factory"]
            self.assertNotIn("publish_issues", server["tools"]["include"])
            self.assertEqual(
                "plan_tasks" in server["tools"]["include"], role == "technical-lead"
            )
            self.assertEqual(server["args"][-2:], [role, "build-" + "f" * 40])
            self.assertFalse(server["sampling"]["enabled"])
            self.assertEqual(after["agent"], before["agent"])
            self.assertFalse(after["kanban"]["dispatch_in_gateway"])
            self.assertEqual(
                after["platform_toolsets"]["acp"], ["skills", "clarify", "mcp-factory"]
            )
            self.assertEqual(
                "factory-issues" in after["platform_toolsets"]["cli"],
                role == "technical-lead",
            )
        for role, changed in [
            ("issue-lead", {}),
            ("technical-lead", {"kanban": {}}),
            ("product-architect", {"mcp_servers": {"other": {}}}),
            ("technical-lead", {"agent": {}}),
            ("technical-lead", {"platform_toolsets": {"cli": ["terminal"]}}),
        ]:
            with self.assertRaises(ValueError):
                profile.native_config(role, before | changed, "/bin/python", "f" * 40)
