"""How many faults must have at least one split to certify the majority?"""
import csv
import io
import sys
from fractions import Fraction
from itertools import combinations
from math import lcm
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import (ALL, INDICES, N, can_fill, inputs, mean, require, subset_limits)


def lower(bounds, joint, free):
    """Free faults may have no split. All faults must have a positive denominator."""
    require(all(joint[i] for i in free), 'An empty denominator would be possible')
    baseline = [int(i not in free) for i in range(N)]
    # Reserve the mandatory splits. An upper bound on the extras in any
    # superset also bounds the extras in a subset.
    rank = [b - sum(baseline[i] for i in ids) for b, ids in zip(bounds, INDICES)]
    for t in reversed(range(ALL)):
        rank[t] = min([rank[t]] + [rank[t | (1 << i)] for i in INDICES[ALL ^ t]])
    require(rank[0] == 0 and rank[ALL] == 69 - sum(baseline), 'Inconsistent margins')
    # One point for each ordering of faults, minimizing over all possible
    # last faults. The integer scale keeps close comparisons exact.
    scale = lcm(*range(1, 70 + max(joint)))
    best = [0]
    for t in range(1, ALL + 1):
        choices = []
        for i in INDICES[t]:
            prev = t ^ (1 << i)
            s = baseline[i] + rank[t] - rank[prev]
            choices.append(best[prev] + s * scale // (s + joint[i]))
        best.append(min(choices))
    return Fraction(best[ALL], scale * N)


def render():
    joint, rooms, totals, envelope = inputs()
    bounds = subset_limits(rooms, totals)
    relaxed = [envelope[len(ids)] for ids in INDICES]
    eligible = [i for i, j in enumerate(joint) if j > 0]
    # Feasibility certificates, not observed fault counts.
    witnesses = {
        0: (1, 3, 13, 1, 17, 1, 1, 8, 1, 1, 22),
        1: (1, 4, 13, 1, 17, 0, 1, 8, 1, 1, 22),
        2: (1, 1, 13, 8, 17, 0, 1, 0, 1, 5, 22),
        9: (4, 0, 13, 8, 17, 0, 0, 0, 0, 5, 22),
    }
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['required_faults_with_split', 'floor_exact', 'floor_percent',
                     'guaranteed_above_half', 'sets_checked'])
    for allowed, x in witnesses.items():
        require(x.count(0) <= allowed and can_fill(rooms, totals, x), 'Invalid witness')
        require(all(s + j > 0 for s, j in zip(x, joint)), 'No passing mitigation')
        sets = list(combinations(eligible, allowed))
        floor = min(lower(bounds, joint, free) for free in sets)
        require(mean(x, joint) == floor, 'Witness does not attain minimum')
        coarse = min(lower(relaxed, joint, free) for free in sets)
        require(coarse == floor if allowed < 2 else coarse < floor,
                'Check whether preserving the fault identities changes the answer')
        require((floor > Fraction(1, 2)) == (allowed < 2), 'Coverage threshold moved')
        if allowed == 1:
            require(floor - Fraction(1, 2) == Fraction(1, 13860), 'Exact margin moved')
        writer.writerow([N - allowed, str(floor), f'{float(100 * floor):.4f}',
                         int(floor > Fraction(1, 2)), len(sets)])
    return out.getvalue().encode()


if __name__ == '__main__':
    result = render()
    path = HERE / 'coverage.csv'
    if sys.argv[1:] == ['--write']:
        path.write_bytes(result)
    require(path.read_bytes() == result, 'Changed coverage table')
    print('Verified equal-fault limits and feasible examples under four coverage rules.')
