"""Verify the field counts by enumerating cells directly, with no set intersections."""
from itertools import product
from pathlib import Path
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import diagnosis as d


def direct(s, g, k):
    """Fix expert conflict counts. Enumerate all cells containing multiple conflicts."""
    for sgk, sg_only, sk_only, gk_only in product(range(min(s,g,k)+1),
                                                range(min(s,g)+1),
                                                range(min(s,k)+1),
                                                range(min(g,k)+1)):
        s_only = s-sgk-sg_only-sk_only
        g_only = g-sgk-sg_only-gk_only
        k_only = k-sgk-sk_only-gk_only
        rest = (k_only,g_only,gk_only,s_only,sk_only,sg_only,sgk)
        if min(rest) < 0 or sum(rest) > 100:
            continue
        sg = s_only+g_only+sk_only+gk_only
        sk = s_only+k_only+sg_only+gk_only
        gk = g_only+k_only+sg_only+sk_only
        yield (100-sum(rest), *rest), (sg,sk,gk)


class TestDiagnosis(unittest.TestCase):
    def test_transcription(self):
        self.assertEqual(d.N, 100)
        self.assertEqual(tuple(d.disagreements()), (5,12,9,3,15,12))
        self.assertEqual([row[3] for row in d.TABLE], [90,76,82,94,70,76])

    def test_direct(self):
        exact = [v for v, q in direct(5,15,12) if q == (12,9,3)]
        self.assertEqual(exact, [(84,0,3,8,1,0,0,4)])
        self.assertEqual(exact, list(d.possibilities(tuple(d.disagreements()))))
        self.assertTrue(d.matches_kappas(exact[0]))

    def test_nonunique_and_impossible(self):
        # Four equally separated labels can admit different numbers of unanimous votes.
        self.assertEqual(len(list(d.possibilities((2,)*6))), 2)
        self.assertEqual(list(d.possibilities((5,12,9,4,15,12))), [])
        with self.assertRaises(ValueError):
            list(d.possibilities((5,12,9,-1,15,12)))

    def test_sensitivity_by_direct_count(self):
        feasible = {v for s,g,k in product(range(4,7),range(14,17),range(11,14))
                    for v,(sg,sk,gk) in direct(s,g,k)
                    if 11 <= sg <= 13 and 8 <= sk <= 10 and 2 <= gk <= 4}
        scenarios = product(*(range(x-1,x+2) for x in d.disagreements()))
        inferred = {v for counts in scenarios for v in d.possibilities(counts)}
        self.assertEqual(feasible, inferred)
        self.assertEqual(len(feasible), 58)
        self.assertEqual({v[-1] for v in feasible}, {2,3,4,5})
        self.assertEqual({v[3]-v[4] for v in feasible}, {5,6,7,8,9})

    def test_result(self):
        r = d.compute()
        self.assertEqual(r, json.loads((HERE / "expected.json").read_text()))
        self.assertEqual(r["split_models"], 12)
        self.assertEqual(r["all_models_differ_from_expert"], 4)
        self.assertEqual(r["default_conflicts_on_splits"], 1)
        self.assertEqual(r["majority_conflicts"], 12)
        self.assertEqual(r["majority_differs_from_kimi"], 0)


if __name__ == "__main__":
    unittest.main()
