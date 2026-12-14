import unittest
from factory_control import episodes, catalog_for


class TestFactory(unittest.TestCase):
    def sample(self, state="in_progress", head="a"):
        return dict(
            github=dict(
                prs=[
                    dict(
                        number=9,
                        head=head,
                        draft=False,
                        checks={
                            "cf-pilot-python": state,
                            "CF Independent Review": "missing",
                        },
                    )
                ]
            ),
            errors=[],
            expired=[],
        )

    def test_ci(self):
        p = episodes(self.sample(), {}, 100)
        self.assertFalse(next(iter(p.values()))["due"])
        self.assertTrue(next(iter(episodes(self.sample(), p, 1900).values()))["due"])

    def test_new_sha(self):
        p = episodes(self.sample(), {}, 100)
        self.assertFalse(
            next(iter(episodes(self.sample(head="b"), p, 2000).values()))["due"]
        )

    def test_handoff(self):
        p = episodes(self.sample("success"), {}, 100)
        self.assertTrue(
            next(iter(episodes(self.sample("success"), p, 700).values()))["due"]
        )

    def test_source_error(self):
        self.assertTrue(
            episodes(dict(errors=["github:source_error"], expired=[]), {}, 0)[
                "github:source_error"
            ]["due"]
        )

    def test_role(self):
        with self.assertRaises(RuntimeError):
            catalog_for("../other")
