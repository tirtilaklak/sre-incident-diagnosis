import unittest
from fractions import Fraction as F
from pair_sensitivity import PAIR, calculate, minimum, possible


class PairChecks(unittest.TestCase):
    def test_conditioning(self):
        rows = calculate()
        self.assertEqual(len(rows), 78)
        self.assertEqual(sum(r["pooled_positive"] for r in rows), 8)
        self.assertEqual(sum(r["by_config_positive"] for r in rows), 15)
        for r in rows:
            self.assertGreaterEqual(F(r["gain_exact"]), 0)
            self.assertEqual(F(r["by_config_exact"])-F(r["pooled_exact"]), F(r["gain_exact"]))
        selected, = [r for r in rows if {r["fault_one"], r["fault_two"]} == PAIR]
        self.assertEqual(F(selected["pooled_exact"]), F(63, 87)-F(9, 48))
        self.assertEqual(F(selected["by_config_exact"]), F(64, 88)-F(8, 47))
        self.assertEqual(selected["gain_pp"], "2.042203")
        self.assertEqual(sum(r["zero_pair_denominator_possible"] for r in rows), 1)

    def test_undefined_and_infeasible(self):
        self.assertEqual(minimum({0, 1}, 0, 2, 1), -1)
        with self.assertRaises(ValueError):
            minimum({0}, 0, 2, 1)
        with self.assertRaises(ValueError):
            possible(6, 33, 4, 3, 5, 1)
