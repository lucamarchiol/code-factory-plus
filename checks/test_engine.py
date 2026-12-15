import unittest

from live import engine as e


class Decisions(unittest.TestCase):
    def test_idle_without_consent(self):
        self.assertEqual(e.next_action(None, None), "idle")
        self.assertEqual(e.next_action(None, ("rev", "pin", 10)), "admit")
        self.assertEqual(e.next_action({"stage": "running"}, None), "reconcile")
        self.assertEqual(e.next_action({"stage": "publication_required"}, None), "hold")
        self.assertEqual(e.next_action({"stage": "ci"}, None), "ci")
        self.assertEqual(e.next_action({"stage": "declined"}, None), "hold")

    def test_receipt_identity(self):
        d = {"id": "t_aa", "run": 23, "head": "a" * 40, "role": "coder"}
        receipt = {**d, "input": "a" * 40, "head": "b" * 40}
        e.validate(d, receipt)
        for mod in [
            {"role": "reviewer"},
            {"run": 24},
            {"input": "c" * 40},
            {"id": "t_bb"},
        ]:
            with self.assertRaises(ValueError):
                e.validate(d, receipt | mod)

    def test_idle_service_without_creating_a_board_or_container(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as d:
            from pathlib import Path

            with (
                patch.object(e, "ACTIVE", Path(d) / "active"),
                patch.object(e, "RESULT", Path(d) / "status"),
                patch.object(e.a, "response", return_value=None),
            ):
                self.assertEqual(e.tick({"release": "x"}, None), 0)
                self.assertEqual(e.read(e.RESULT)["stage"], "idle")

    def test_receipt_not_reused_for_new_head(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(e, "RESULT", Path(td) / "status"),
        ):
            view = e.emit(
                {"release": "x"},
                "ci",
                {"head": "b" * 40, "review": "CHANGES", "review_head": "a" * 40},
            )
            self.assertNotIn("review", view)
