import tempfile
import unittest
from pathlib import Path

from cf2.repository import Repo


class TestCheckout(unittest.TestCase):
    def test_receipt_requires_verified_base(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Repo(Path(d), 42)
            src = Path(d) / "base"
            (src / "codefactorydata").mkdir(parents=True)
            (src / "codefactorydata/brief.md").write_text("criteria")
            oid = repo.init(src, "dev")
            receipt = repo.checkout_proof("dev", oid, oid)
            self.assertIn("dev", receipt)
            self.assertIn(oid, receipt)
            self.assertIn("/work", receipt)
            with self.assertRaises(ValueError):
                repo.checkout_proof("dev", "c" * 40, oid)
