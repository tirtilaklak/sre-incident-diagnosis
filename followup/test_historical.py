from collections import Counter
import csv
import io
import itertools
import unittest

import historical as h


def illustration(endpoint):
    # Constructed feasible counts shipped with the original analysis. No observed trials.
    with (h.ROOT / "bounds/results/feasible_examples_not_trials.csv").open() as source:
        return [[r["problem_id"], r["configuration"], "test-only", "3", r["joint"],
                 r["possible_D_only"], r["possible_M_only"], r["possible_neither"]]
                for r in csv.DictReader(source) if r["endpoint"] == endpoint]


def run_rows(rows, header=h.HEADER, partial=False):
    stream = io.StringIO()
    csv.writer(stream).writerows([header, *rows])
    stream.seek(0)
    return h.check_counts(stream, "test-only", partial)


class Historical(unittest.TestCase):
    def test_endpoint_counts(self):
        for endpoint, total in (("pair_min", 72), ("pair_max", 64)):
            rows = illustration(endpoint)
            support = len({r[0] for r in rows if r[0] not in h.PAIR and int(r[6]) > 0})
            self.assertEqual(run_rows(reversed(rows)), (104, total, total, support))
            small = [r for r in rows if r[0] in h.PAIR and r[4] != "3"]
            self.assertEqual(run_rows(small, partial=True), (7, total, total, None))

    def test_partial(self):
        rows = illustration("pair_min")
        full = next(r for r in rows if r[0] in h.PAIR and r[4] == "3")
        self.assertEqual(run_rows([full], partial=True), (1, 64, 72, None))
        two = next(r for r in rows if r[0] in h.PAIR and r[1] == "stratus_s_noisy" and r[4] == "1")
        self.assertEqual(run_rows([two], partial=True), (1, 66, 72, None))
        with self.assertRaises(ValueError):
            run_rows([], partial=True)

    def test_input_contract(self):
        rows = illustration("pair_min")
        for i, value in [(0, "unknown"), (1, "other"), (2, "wrong"), (2, ""), (3, "2"),
                         (4, "-1"), (5, "2.0"), (5, " 1"), (6, "1"), (7, "")]:
            bad = rows[0].copy()
            bad[i] = value
            with self.subTest(i=i, value=value), self.assertRaises(ValueError):
                run_rows([bad, *rows[1:]])
        for bad in [rows[:-1], rows + rows[:1], rows[:-1] + rows[:1], [rows[0] + ["extra"], *rows[1:]]]:
            with self.assertRaises(ValueError):
                run_rows(bad)
        with self.assertRaises(ValueError):
            run_rows(rows, header=h.HEADER + ("name",))

    def test_joint_swap_preserving_margins(self):
        rows = illustration("pair_min")
        a, b = rows[:2]
        self.assertEqual(a[1], b[1])
        a[4:], b[4:] = b[4:], a[4:]
        with self.assertRaisesRegex(ValueError, "figure"):
            run_rows(rows)

    def test_reconcile_all_grades_even_inside_range(self):
        rows = illustration("pair_min")
        row = next(r for r in rows if int(r[5]))
        row[5], row[7] = str(int(row[5]) - 1), str(int(row[7]) + 1)
        with self.assertRaisesRegex(ValueError, "Table 4"):
            run_rows(rows)

    def test_brute_force_small_strata(self):
        # Enumerate the actual occupied slots independently of the recursion.
        cases = []
        for a, b, c in itertools.product(range(3), repeat=3):
            slots = "P" * a + "S" * b + "R" * c
            for n in range(len(slots) + 1):
                choices = {(n - x.count("P"), x.count("S")) for x in itertools.combinations(slots, n)}
                cases.append(((n, a, b, c), choices))
        for (s1, first), (s2, second) in itertools.product(cases, repeat=2):
            expected = {}
            for (i, a), (j, b) in itertools.product(first, second):
                expected[i+j] = max(expected.get(i+j, 0), a+b)
            self.assertEqual(h.concentration([s1, s2]), expected)

    def test_public_frontier(self):
        rows = list(h.frontier(*h.public()))
        self.assertEqual([row[6] for row in rows], [61, 62, 63, 64, 65, 66, 67, 68, 68])
        self.assertEqual([row[7] for row in rows], list(range(64, 73)))
        self.assertEqual([row[-1] for row in rows], [28] * 8 + [25])
        # Check the minimum number of faults independently. Force all splits
        # outside the chosen eleven-subset onto the pair, stratum by stratum.
        margins, joint = h.public()
        ids = sorted(set(next(iter(joint.values()))) - h.PAIR)
        for size in (5, 6):
            attainable = Counter()
            for subset in itertools.combinations(ids, size):
                lo = hi = 0
                for c, row in joint.items():
                    total = margins[c][2]
                    need = max(0, total - sum(3 - row[p] for p in h.PAIR))
                    room = min(total, sum(3 - row[p] for p in subset))
                    if need > room:
                        break
                    lo += need
                    hi += room
                else:
                    attainable.update(range(lo, hi+1))
            if size == 5:
                self.assertEqual(attainable, {})
            else:
                self.assertEqual(attainable, {r[0]: r[-1] for r in rows})


if __name__ == "__main__":
    unittest.main()
