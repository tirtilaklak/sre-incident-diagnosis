from pathlib import Path
import shutil
import tempfile
import unittest
from inventory import integrity, ROSTER, SUMS

ROOT = Path(__file__).resolve().parents[1]


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.copy = Path(tmp.name)
        for name in [SUMS] + (ROOT / ROSTER).read_text().splitlines():
            (self.copy / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.copy / name)
        self.sums = self.copy / SUMS
        self.demo = self.copy / "demo/index.html"

    def test_missing_file_and_checksum(self):
        self.demo.unlink()
        lines = self.sums.read_text().splitlines(keepends=True)
        self.sums.write_text("".join(s for s in lines if not s.endswith("  demo/index.html\n")))
        with self.assertRaisesRegex(ValueError, "Inventory differs from roster.*demo/index"):
            integrity(self.copy)

    def test_removing_essential_path_from_roster(self):
        roster = self.copy / ROSTER
        roster.write_text(roster.read_text().replace("demo/index.html\n", ""))
        with self.assertRaisesRegex(ValueError, "absent required files"):
            integrity(self.copy)

    def test_corruption(self):
        self.demo.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "Missing or changed file"):
            integrity(self.copy)

    def test_duplicate(self):
        self.sums.write_text(self.sums.read_text() + self.sums.read_text().splitlines()[0] + "\n")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            integrity(self.copy)

    def test_symlink(self):
        alternate = self.copy / "copy.html"
        self.demo.rename(alternate)
        self.demo.symlink_to(alternate)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            integrity(self.copy)
