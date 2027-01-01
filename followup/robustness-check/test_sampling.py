"""Independent finite checks for the sampling thresholds and exact objective."""
import csv
import io
import sys
import unittest
from fractions import Fraction as F
from itertools import combinations_with_replacement, product, permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sampling as model


def score(rates, weights):
    return sum(r * w for r, w in zip(rates, weights)) / sum(weights)


class TestSampling(unittest.TestCase):
    def test_all_small_weight_patterns(self):
        # Exhaust the box corners in place of sorting by rate. Include all
        # equal, zero rates, repeated rates, and a tie on one fault.
        for row in combinations_with_replacement(range(5), 4):
            for ratio in [F(1), F(5, 4), F(3, 2), F(3)]:
                expected = min(score([F(k, 4) for k in row], weights)
                               for weights in product([F(1), ratio], repeat=4))
                self.assertEqual(model.lowest(row, 4, ratio), expected)

    def test_ratio_boundary(self):
        # Artificial rates chosen to show an exact strict-to-tie transition.
        row = [F(1, 7), F(1, 5), F(1, 4), F(1, 4), F(1, 4), F(1, 3),
               F(3, 4), F(8, 9), F(13, 14), F(1), F(1)]
        excess = sum((p - F(1, 2)) for p in row[6:])
        deficit = sum((F(1, 2) - p) for p in row[:6])
        self.assertEqual(excess / deficit, F(2605, 1983))
        self.assertGreater(score(row, [2604]*6 + [1983]*5), F(1, 2))
        self.assertEqual(score(row, [2605]*6 + [1983]*5), F(1, 2))
        self.assertLess(score(row, [2606]*6 + [1983]*5), F(1, 2))
        self.assertEqual(score(row, [3]*6 + [2]*5), F(16901, 35280))

    def test_probability_boundary(self):
        # Different synthetic rates realize the uniform and transfer limits.
        row = [F(1, 5), F(1, 4), F(1, 4), F(1, 4), F(1, 3), F(1, 3),
               F(1, 2), F(8, 9), F(13, 14), F(1), F(1)]
        weights = [1008] * 11
        self.assertEqual(score(row, weights), F(7477, 13860))
        self.assertEqual(score(row[:-1], weights[:-1]), F(6217, 12600))
        for transfer, expected_sign in [(546, 1), (547, 0), (548, -1)]:
            w = [1008 + transfer] + [1008] * 9 + [1008 - transfer]
            self.assertEqual(sum(w), 11088)
            margin = score(row, w) - F(1, 2)
            self.assertEqual((margin > 0) - (margin < 0), expected_sign)

    def test_reject_bad_inputs(self):
        with self.assertRaises(ValueError):
            model.lowest([2, 1], 4, F(3, 2))
        with self.assertRaises(ValueError):
            model.lowest([1, 2], 4, F(1, 2))

    def test_ticket_designs(self):
        # Try the 55,440 placements without using the subset optimizer.
        joint = model.inputs()[0]
        self.assertEqual(joint, [3, 6, 1, 2, 0, 1, 3, 1, 4, 3, 0])
        self.assertEqual(len(set(model.order())), 11)
        self.assertEqual(model.order(), sorted(model.order()))
        scale = model.lcm(*range(1, 29))
        for high, tickets, answer in [
            (True, [3, 3, 2, 3, 2, 2, 3, 2, 3, 3, 2], F(16901, 35280)),
            (False, [2, 2, 3, 3, 3, 3, 2, 3, 2, 2, 3], F(1147, 1960)),
        ]:
            self.assertEqual(model.policy(joint, high), tickets)
            self.assertEqual(model.fixed_mix(tickets), answer)
            baseline = [scale * w // (j + 1) for w, j in zip(tickets, joint)]
            excess = [[w * scale * n // (n + j) - b for w, j, b in zip(tickets, joint, baseline)]
                      for n in (22, 17, 13, 8, 3)]
            cost = min(sum(c[k] for k, c in zip(p, excess))
                       for p in permutations(range(11), 5))
            # Ignoring fault identities gives a valid lower bound. For the
            # low-joint design that relaxation is strictly too pessimistic.
            relaxed = F(sum(baseline) + cost, 28 * scale)
            self.assertEqual(relaxed, answer if high else F(129, 224))
            self.assertLessEqual(relaxed, answer)
            if not high:
                self.assertGreater(relaxed, F(1, 2))

    def test_tickets_with_omissions_and_errors(self):
        self.assertEqual(model.fixed_mix([1] * 11), F(7477, 13860))
        self.assertEqual(model.fixed_mix([1] * 10 + [0]), F(6217, 12600))
        self.assertEqual(model.fixed_mix([0] * 10 + [1]), F(1))
        for weights in ([0] * 11, [1] * 10, [1] * 12, [1] * 10 + [-1],
                        [1] * 10 + [0.5], [1] * 10 + [True]):
            with self.assertRaises(ValueError):
                model.fixed_mix(weights)

    def test_all_reported_floors(self):
        output = model.render()
        self.assertEqual(output, (HERE / 'sampling.csv').read_bytes())
        rows = list(csv.DictReader(io.StringIO(output.decode())))
        self.assertEqual(len(rows), 9)
        rates = [F(r['floor_exact']) for r in rows]
        self.assertEqual(rates[:7], sorted(rates[:7], reverse=True))
        self.assertEqual([r['strict_majority'] for r in rows], list('111000000'))
        for r in rows:
            self.assertEqual(r['floor_pct'], f"{float(100 * F(r['floor_exact'])):.5f}")


if __name__ == '__main__':
    unittest.main()
