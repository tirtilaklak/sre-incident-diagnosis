import csv
import importlib.util
import unittest
from pathlib import Path

# Offline tests use only the standard library. Pillow is needed only for rendering.
module = Path(__file__).with_name("verify.py")
spec = importlib.util.spec_from_file_location("cells", module)
cells = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cells)


class CellChecks(unittest.TestCase):
    def setUp(self):
        with (module.parents[1] / "bounds/joint.csv").open() as f:
            self.cells = {(r["problem_id"], column): int(value)
                          for r in csv.DictReader(f) for column, value in r.items()
                          if column.endswith(("_clean", "_noisy"))}

    def test_swapped_within_ported(self):
        cells.compare_cells(self.cells)
        a = "pvc_claim_mismatch", "claude_clean"
        b = "revoke_auth_mongodb-1", "claude_clean"
        self.assertEqual((self.cells[a], self.cells[b]), (3, 2))
        self.cells[a], self.cells[b] = self.cells[b], self.cells[a]
        with self.assertRaisesRegex(ValueError, "pvc_claim_mismatch.*revoke_auth_mongodb-1"):
            cells.compare_cells(self.cells)

    def test_incomplete(self):
        self.cells.popitem()
        with self.assertRaisesRegex(ValueError, "Missing"):
            cells.compare_cells(self.cells)
