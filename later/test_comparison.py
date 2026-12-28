import unittest
from fractions import Fraction as F
from comparison import completion_bounds, historical, meld, radar, rows


class ComparisonChecks(unittest.TestCase):
    def test_roster(self):
        data = rows("later/shared.csv")
        for changed in (data[:-1], data[1:]+[data[-1]], data+[data[0]]):
            with self.assertRaises(ValueError):
                meld(changed)
        m = meld(data)
        self.assertEqual((m["recorded_split"], m["recorded_passes"], m["missing_mitigation"]),
                         (3, 18, 9))
        self.assertEqual(m["missing_completion_range"], ["3/25", "8/23"])

    def test_missing_is_not_failure(self):
        self.assertEqual(completion_bounds([("True", "True"), ("missing", "missing")]),
                         (0, F(1, 2)))
        with self.assertRaises(ValueError):
            completion_bounds([("True", "False")])

    def test_separate_runs(self):
        h, r = historical(), radar()
        self.assertEqual(h["endpoints"], [dict(split=43, mitigation=50), dict(split=45, mitigation=52)])
        self.assertEqual((r["assumed_attempts"], r["D"], r["M"], r["joint"]), (270, 267, 259, 257))
        self.assertEqual((r["at_most_split"], r["at_least_mitigation"]), (2, 22))
        self.assertEqual(F(r["upper_bound"]), F(2, 22))
