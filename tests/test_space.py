import io
import tarfile
import tempfile
import unittest
from pathlib import Path

from cf2 import space


class Workspace(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "src"
            src.mkdir()
            (src / "app").mkdir()
            (src / "app/page.html").write_text("caffè")
            dst = Path(d) / "next"
            space.unpack(space.pack(src), dst)
            self.assertEqual((dst / "app/page.html").read_text(), "caffè")

    def test_bad_output(self):
        for name, kind in [
            ("a/../../out", tarfile.REGTYPE),
            ("ok", tarfile.SYMTYPE),
            (".git/config", tarfile.REGTYPE),
            ("/etc/zzz", tarfile.REGTYPE),
            ("app/.env", tarfile.REGTYPE),
        ]:
            with tempfile.TemporaryDirectory() as d:
                b = io.BytesIO()
                with tarfile.open(fileobj=b, mode="w") as t:
                    i = tarfile.TarInfo(name)
                    i.type = kind
                    t.addfile(i)
                with self.assertRaises(ValueError):
                    space.unpack(b.getvalue(), Path(d) / "next")
