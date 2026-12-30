import unittest
from fractions import Fraction
from recount_split import REPORTED_OTHER, shares, public, frontier


class Split(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m, j = public()
        cls.inputs = (m, j, {row[0] for row in frontier(m, j)})

    def test_report(self):
        self.assertEqual(shares(REPORTED_OTHER, *self.inputs),
                         (Fraction(69,72), Fraction(69,93), Fraction(3,42)))

    def test_edges(self):
        self.assertEqual(shares(64, *self.inputs)[1:], (Fraction(64,88), Fraction(8,47)))
        self.assertEqual(shares(72, *self.inputs), (1, Fraction(72,96), 0))
        for value in [63, 73, 69.0, '69', None]:
            with self.assertRaises(ValueError):
                shares(value, *self.inputs)
