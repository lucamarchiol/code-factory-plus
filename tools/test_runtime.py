import unittest

import check
import runtime


class Policy(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(set(runtime.PLAN["roles"]), set(check.LOCK))
        self.assertEqual(set(check.POLICY["roles"]), set(check.LOCK))
        for role in check.LOCK:
            cfg = runtime.resolve(role)
            self.assertEqual(
                cfg["model"], {"provider": "openai-codex", "default": "gpt-6.3-astra"}
            )
            self.assertEqual(cfg["fallback_providers"], [])
            self.assertFalse(cfg["memory"]["memory_enabled"])
            self.assertFalse(cfg["kanban"]["dispatch_in_gateway"])
            self.assertEqual(cfg["agent"]["reasoning_overrides"], {})
            self.assertGreater(cfg["agent"]["max_turns"], 0)
            self.assertEqual(
                cfg["agent"]["run_budget_seconds"],
                runtime.PLAN["roles"][role]["run_minutes"] * 60,
            )

    def test_escalation_is_not_sticky(self):
        for role, normal, elevated in [
            ("software-architect", "high", "xhigh"),
            ("orchestrator", "medium", "high"),
            ("coder", "medium", "high"),
            ("reviewer", "high", "xhigh"),
        ]:
            cause = runtime.PLAN["roles"][role]["triggers"][0]
            self.assertEqual(
                runtime.resolve(role, cause)["agent"]["reasoning_effort"], elevated
            )
            self.assertEqual(runtime.resolve(role)["agent"]["reasoning_effort"], normal)
            with self.assertRaises(ValueError):
                runtime.resolve(role, cause, used=True)

    def test_no_escalation_for_infrastructure_or_assistant(self):
        self.assertEqual(
            runtime.resolve("orchestrator-assistant")["agent"]["reasoning_effort"],
            "low",
        )
        for role in check.LOCK:
            for reason in ("quota", "network", "missing_access", "max", "manual"):
                with self.assertRaises(ValueError):
                    runtime.resolve(role, reason)
        with self.assertRaises(ValueError):
            runtime.resolve("orchestrator-assistant", "technical_conflict")

    def test_gate(self):
        self.assertEqual(runtime.admit(1, False, False, False), "run")
        self.assertEqual(runtime.admit(2, False, False, False), "run")
        self.assertEqual(runtime.admit(1, True, False, False), "wait_quota")
        self.assertEqual(runtime.admit(2, False, True, False), "wait_capacity")
        self.assertEqual(runtime.admit(3, False, False, False), "human")
        self.assertEqual(runtime.admit(1, False, False, True), "reconcile")
        for val in (0, -1, None, True, "1"):
            with self.assertRaises(ValueError):
                runtime.admit(val, False, False, False)
        with self.assertRaises(ValueError):
            runtime.admit(1, "false", False, False)

    def test_snapshot_only(self):
        self.assertFalse(
            any(
                t.startswith("kanban_")
                for t in check.tools_for("orchestrator-assistant")
            )
        )

    def test_dispatcher(self):
        cfg = runtime.PLAN["dispatcher"]["kanban"]
        self.assertEqual(cfg["dispatch_profiles"], ["coder", "reviewer"])
        self.assertEqual(cfg["max_in_progress"], 2)
        self.assertEqual(cfg["max_in_progress_per_profile"], 1)
        self.assertFalse(cfg["auto_decompose"])
        self.assertFalse(cfg["auto_subscribe_on_create"])
        self.assertTrue(cfg["review_dispatch"])

    def test_quota(self):
        for pct, expected in [
            (100, "normal"),
            (20, "normal"),
            (19, "finish_only"),
            (10, "finish_only"),
            (9, "pause"),
            (0, "pause"),
            (None, "serial"),
        ]:
            self.assertEqual(runtime.quota_action(pct), expected)
        self.assertEqual(runtime.quota_action(None, exhausted=True), "pause")
        for value in (101, -1, True, "25", float("nan")):
            with self.assertRaises(ValueError):
                runtime.quota_action(value)
