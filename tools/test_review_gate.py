import unittest
from review_gate import BOT, Stop, verdict, require_rules


class TestGate(unittest.TestCase):
    def test_verdict(self):
        row = dict(
            state="APPROVED",
            commit_id="a" * 40,
            user=dict(id=BOT, login="lm-code-factory-review[bot]", type="Bot"),
        )
        self.assertEqual(verdict([row], "a" * 40, 1), row)
        for rows, head, author in [
            ([], "a" * 40, 1),
            ([row], "b" * 40, 1),
            ([row], "a" * 40, BOT),
            ([dict(row, state="DISMISSED")], "a" * 40, 1),
            ([row, dict(row, state="CHANGES_REQUESTED")], "a" * 40, 1),
        ]:
            with self.assertRaises(Stop):
                verdict(rows, head, author)

    def test_producer(self):
        checks = [
            dict(context="cf-pilot-python", integration_id=15368),
            dict(context="CF Independent Review", integration_id=6207103),
        ]
        rows = [
            dict(type="deletion"),
            dict(type="non_fast_forward"),
            dict(
                type="pull_request",
                parameters=dict(
                    allowed_merge_methods=["squash"],
                    required_review_thread_resolution=True,
                ),
            ),
            dict(
                type="required_status_checks",
                parameters=dict(
                    strict_required_status_checks_policy=True,
                    required_status_checks=checks,
                ),
            ),
        ]
        require_rules(rows)
        checks[1]["integration_id"] = 6207081
        with self.assertRaises(Stop):
            require_rules(rows)
