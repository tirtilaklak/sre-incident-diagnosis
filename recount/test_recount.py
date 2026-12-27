"""Run offline with python3 -B -m unittest discover -s recount from the repo root."""
import copy
from decimal import Decimal
import unittest
from unittest.mock import Mock

import recount as r


class Reconstruction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = r.load_input()
        cls.output = r.generate(cls.source)

    def test_missing_input(self):
        with self.assertRaises(FileNotFoundError):
            r.load_input(r.ROOT / "inputs" / "missing.json")

    def test_corrupt_and_altered_inputs(self):
        raw = r.INPUT.read_bytes()
        changed = raw.replace(b'"61.5"', b'"61.6"', 1)
        self.assertNotEqual(changed, raw)
        for value in [raw[:160], b"{}", b"", changed, raw + b" "]:
            with self.subTest(length=len(value)), self.assertRaisesRegex(ValueError, "pinned"):
                path = Mock()
                path.read_bytes.return_value = value
                r.load_input(path)

    def test_rounding_and_ties(self):
        self.assertEqual(r.invert("0.0", 2000), [0])
        self.assertEqual(r.invert("0.1", 2000), [1, 2])
        self.assertEqual(r.invert("100.0", 2000), [1999, 2000])
        self.assertEqual(r.invert("72.6", 270), [196])
        self.assertEqual(r.invert("72.7", 270), [])
        self.assertEqual(r.ratio(1, 16, 1, 3), "0.063")
        self.assertEqual(r.ratio(1, 0), "")

    def test_invalid_or_ambiguous(self):
        for rate in ["-1.0", "102.0", "1.55", "NaN"]:
            with self.assertRaises(ValueError):
                r.invert(rate, 270)
        for triple in [["10.0", "20.0", "30.0"], ["90.0", "90.0", "70.0"]]:
            with self.assertRaises(ValueError):
                r.candidates(triple, 10)
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            r.score_row({}, "All", ["50.0", "50.0", "30.0"], 2000, 1)

    def test_strata_corruption(self):
        altered = copy.deepcopy(self.source)
        altered["sregym"]["rows"][0]["table4"][0][0] = "69.6"
        with self.assertRaisesRegex(ValueError, "Table 4 vs 3"):
            r.generate(altered)

    def test_table5_discrepancy_preserved(self):
        bad = [row for row in self.output["table5"] if not row["agrees"]]
        self.assertEqual(len(bad), 1)
        row = bad[0]
        self.assertEqual((row["M_pass"], row["denominator"], row["published"], row["rounded"]),
                         (164, 196, "0.836", "0.837"))
        altered = copy.deepcopy(self.source)
        altered["sregym"]["rows"][4]["table5"][0] = "0.837"
        with self.assertRaisesRegex(ValueError, "Table 5"):
            r.generate(altered)

    def test_reconstruction(self):
        rows = self.output["sregym"]
        self.assertEqual(len(rows), 32)
        for row in rows:
            self.assertEqual(row["feasible_tables"], 1)
            for key in r.CELLS:
                self.assertEqual(row[key+"_min"], row[key+"_max"])
            for key in ("D", "M", "joint"):
                self.assertEqual(r.ratio(row[key], row["n"], 100, 1), row[key+"_pct"])
            self.assertLessEqual(row["floor_M_only"], row["floor_given_strata"])
            self.assertLessEqual(row["floor_given_strata"], row["M_only"])
            self.assertLessEqual(row["M_only"], row["ceiling_given_strata"])
            self.assertLessEqual(row["ceiling_given_strata"], row["ceiling_M_only"])
            self.assertEqual(row["excess_over_floor"], min(row["D_only"], row["M_only"]))
        self.assertEqual([x["M_only"] for x in rows if x["group"] == "All"],
                         [64, 58, 35, 41, 40, 61, 28, 43])
        self.assertEqual([(x["M_only"], x["M"]) for x in self.output["strata"]],
                         [(143, 536), (155, 677), (72, 135), (370, 1348)])
        total = self.output["strata"][-1]
        self.assertEqual([total[k] for k in ("n", "D", "M", "joint", "neither")],
                         [2160, 1231, 1348, 978, 559])
        self.assertEqual([total[k] for k in ("pooled_margin_floor", "floor_summed_over_configs",
                         "floor_summed_over_configs_and_groups", "min_distinct_problems",
                         "max_distinct_problems")], [117, 134, 152, 24, 90])

    def test_table12_means_and_sweops_cells(self):
        self.assertEqual([row["attempts_difference"] for row in self.output["table12"]],
                         list(map(Decimal, ["1.94", "0.06", "0.11", "-0.05"])))
        self.assertEqual([(row["recovery_only"], row["recoveries"])
                          for row in self.output["sweops"]], [(8,17), (12,29)])
        altered = copy.deepcopy(self.source)
        altered["sweops"]["rows"][0]["cells"][0] += 1
        with self.assertRaisesRegex(ValueError, "SWEOps"):
            r.generate(altered)

    def test_boards_are_separate(self):
        self.assertEqual([(row["board"], row["noise"], row["entries"],
                           row["zero_displayed_gap"], row["table3_matches"])
                          for row in self.output["leaderboard_summary"]],
                         [("sregym-1120", False, 11, 0, 4), ("sregym-1120", True, 5, 0, 4),
                          ("sregym-lite-1004", False, 31, 14, 0)])
        self.assertFalse(any("n" in row for row in self.output["leaderboard"]))

    def test_committed_files(self):
        for name, rows in self.output.items():
            self.assertEqual((r.ROOT / "results" / (name + ".csv")).read_bytes(), r.serialize(rows))


if __name__ == "__main__":
    unittest.main()
