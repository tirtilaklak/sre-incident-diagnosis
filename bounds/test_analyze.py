import unittest, itertools, tempfile
from unittest.mock import patch
import analyze as a
class TestBounds(unittest.TestCase):
    def test_exhaustive(self):
        for n in range(1,5):
            for caps in itertools.product(range(4), repeat=n):
                for k in range(n+1):
                    reachable={}
                    for alloc in itertools.product(*(range(c+1) for c in caps)):
                        reachable.setdefault(sum(alloc),set()).add(sum(alloc[:k]))
                    for total,possible in reachable.items():
                        lo,hi=a.bounds(total,sum(caps[:k]),sum(caps[k:]))
                        self.assertEqual(set(range(lo,hi+1)),possible)
    def test_invalid(self):
        for xs in [(10,4,5),(1,-1,0),(1,2,0.5)]:
            with self.assertRaises(ValueError):a.bounds(*xs)
    def test_empty_denominator(self):
        self.assertEqual(a.result([1],0,0,0)['share_min_pct'],'')
        self.assertEqual(a.result([1],0,0,1)['M_can_be_zero'],1)
    def test_sensitivity(self):
        d=a.generate();p=d['all_pairs']
        self.assertEqual(len(p),78)
        self.assertEqual([r['pair_joint'] for r in p[:2]],[39,27])
        self.assertEqual((p[0]['only_min'],p[0]['only_max']),(64,72))
        for row in d['feasible_examples_not_trials']:
            self.assertEqual(sum(list(row.values())[3:]),3)
    def test_corruption(self):
        rows=(a.ROOT/'bounds/joint.csv').read_bytes().splitlines(keepends=True)
        with tempfile.TemporaryDirectory() as tmp, patch.object(a,'ROOT',a.Path(tmp)):
            for bad in [rows[:-1],rows+[rows[3]],rows[:1]+rows[2:3]+rows[1:2]+rows[3:]]:
                (a.ROOT/'test.csv').write_bytes(b''.join(bad))
                with self.assertRaises(ValueError):a.read('test.csv',a.hashlib.sha256(b''.join(rows)).hexdigest())
