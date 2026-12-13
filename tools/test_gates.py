import unittest

from gates import heartbeat, review_ready


class Gates(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.pr = {
            "repo": "example/alfa",
            "number": 4,
            "state": "OPEN",
            "base": "dev",
            "draft": False,
            "head": self.sha,
        }
        self.check = {
            "name": "factory/test",
            "app": 12,
            "sha": self.sha,
            "result": "success",
        }
        self.data = {
            "repo": "example/alfa",
            "number": 4,
            "head": self.sha,
            "required": [("factory/test", 12)],
            "pr": self.pr,
            "checks": [self.check],
        }

    def test_exact_target(self):
        self.assertTrue(review_ready(**self.data))
        for k, v in [
            ("head", "b" * 40),
            ("repo", "example/beta"),
            ("number", 5),
            ("state", "MERGED"),
            ("base", "main"),
            ("draft", True),
            ("draft", None),
        ]:
            self.assertFalse(review_ready(**{**self.data, "pr": {**self.pr, k: v}}))

    def test_unproven_checks(self):
        for rows in [[], [self.check, self.check], [{}], None]:
            self.assertFalse(review_ready(**{**self.data, "checks": rows}))
        for key in ["name", "app", "sha", "result"]:
            for bad in [None, "pending", "failure", "skipped", "neutral", False]:
                self.assertFalse(
                    review_ready(**{**self.data, "checks": [{**self.check, key: bad}]})
                )
        for req in [
            [],
            [("factory/test", None)],
            [("factory/test", 12), ("other", 12)],
        ]:
            self.assertFalse(review_ready(**{**self.data, "required": req}))

    def test_invalid_facts(self):
        for sha in ["", "x" * 40, "a" * 7, None]:
            self.assertFalse(
                review_ready(
                    **{
                        **self.data,
                        "head": sha,
                        "pr": {**self.pr, "head": sha},
                        "checks": [{**self.check, "sha": sha}],
                    }
                )
            )

    def test_wake_only_for_residuals(self):
        for phase, threshold in [("pending_ci", 30), ("handoff", 10), ("stalled", 20)]:
            self.assertEqual(
                heartbeat(phase, threshold - 1, "new"), {"wakeAgent": False}
            )
            self.assertTrue(heartbeat(phase, threshold, "new")["wakeAgent"])
            self.assertFalse(heartbeat(phase, threshold, "delivered")["wakeAgent"])
            self.assertTrue(heartbeat(phase, threshold, "changed")["wakeAgent"])
        self.assertFalse(heartbeat("healthy", 120, "new")["wakeAgent"])
        self.assertTrue(heartbeat("retry_exhausted", 0, "new")["wakeAgent"])
        self.assertTrue(heartbeat("source_error", 0, "new")["wakeAgent"])
        self.assertFalse(heartbeat("recovering", 120, "new")["wakeAgent"])

    def test_invalid_or_uncertain_never_healthy(self):
        for row in [
            ("unknown", 10, "new"),
            ("handoff", -1, "new"),
            ("stalled", 1, "uncertain"),
            ("healthy", True, "new"),
        ]:
            with self.assertRaises(ValueError):
                heartbeat(*row)
