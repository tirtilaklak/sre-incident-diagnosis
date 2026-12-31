"""Bound the mean share over faults. Uses only previously published inputs."""
from collections import deque
from fractions import Fraction as F
from itertools import permutations
from math import lcm
from pathlib import Path
import argparse
import csv
import hashlib
import io
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from historical import PAIR, public, require, pinned

# Synthetic column totals in alphabetical fault order. None are observations.
LOW = (1, 3, 13, 1, 17, 1, 1, 8, 1, 1, 22)
LOW_ALT = (1, 5, 13, 1, 17, 1, 1, 6, 1, 1, 22)
HIGH = (8, 10, 5, 7, 1, 6, 8, 6, 9, 8, 1)
THREE = (3, 6, 13, 2, 17, 1, 3, 1, 4, 3, 16)
UNCOVERED = (8, 10, 5, 7, 0, 6, 8, 6, 9, 8, 2)
N = 11
ALL = (1 << N) - 1
INDICES = [[i for i in range(N) if t & (1 << i)] for t in range(ALL+1)]


def inputs():
    require(hashlib.sha256((HERE/'plan.md').read_bytes()).hexdigest() ==
            '8333032fa6ce8b9f2a770f3252b39fc8f475c08dd8576fb2573822f831ad5f4d', 'Plan changed')
    note = pinned('followup/recount.md',
                  '1152d877a22173b47d87362f5ab2459f6d3d9af1f3e36efd67c3ecf1cef89a50')
    require('69' in note and '60 of 63' in note, 'Check reported assumptions')
    table = pinned('followup/concentration.csv',
                   'e59b48373347c4878ac894be3ccf3a2ccd25293018583fb3d9770ab2f045154c')
    row = next(x for x in csv.DictReader(io.StringIO(table)) if x['eleven_total'] == '69')
    envelope = [int(row[f'max_on_{k}']) for k in range(N+1)]
    m, j = public()
    tasks = sorted(set(next(iter(j.values()))) - PAIR)
    joint = [sum(r[k] for r in j.values()) for k in tasks]
    rooms = [[3-j[c][k] for k in tasks]+[sum(3-j[c][k] for k in PAIR)] for c in m]
    totals = [r[2] for r in m.values()]
    require(len(tasks) == N and sum(joint) == 24 and sum(totals) == 72, 'Wrong cohort')
    return joint, rooms, totals, envelope


def can_fill(rooms, totals, x):
    """Integer flow from settings through fault cells to synthetic totals."""
    if len(x) != N or sum(x) != 69 or min(x) < 0:
        return False
    rows = len(totals)
    sink = rows+N+2
    g = [[0]*(sink+1) for _ in range(sink+1)]
    for i, amount in enumerate(totals, 1):
        g[0][i] = amount
        for k, v in enumerate(rooms[i-1], rows+1):
            g[i][k] = v
    for k, amount in enumerate((*x, 3), rows+1):
        g[k][sink] = amount
    sent = 0
    while sent < sum(totals):
        q = deque([0])
        prev = {0: None}
        while q and sink not in prev:
            u = q.popleft()
            for v, cap in enumerate(g[u]):
                if cap and v not in prev:
                    q.append(v)
                    prev[v] = u
        if sink not in prev:
            return False
        v = sink
        while v:
            u = prev[v]
            g[u][v] -= 1
            g[v][u] += 1
            v = u
        sent += 1
    return True


def subset_limits(rooms, totals):
    bounds = []
    for ids in INDICES:
        alone = with_pair = 0
        for row, count in zip(rooms, totals):
            cap = sum(row[i] for i in ids)
            alone += min(count, cap)
            with_pair += min(count, cap+row[-1])
        bounds.append(min(alone, with_pair-3))
    return bounds


def mean(x, joint):
    return sum(F(s, j+s) for s, j in zip(x, joint))/N


def permute_low(envelope, retained, joint):
    """Minimize over all permutations of the most concentrated profile."""
    cum = [min(c, retained-N+k) for k, c in enumerate(envelope)]
    profile = [b-a for a, b in zip(cum, cum[1:])]
    require(profile == sorted(profile, reverse=True) and min(profile) >= 1, 'Bad profile')
    heavy = [v for v in profile if v > 1]
    scale = lcm(*range(1, max(profile)+max(joint)+1))
    start = sum(scale//(j+1) for j in joint)
    cost = [[s*scale//(s+j)-scale//(1+j) for j in joint] for s in heavy]
    minimum = min(sum(row[i] for row, i in zip(cost, p))
                  for p in permutations(range(N), len(heavy)))
    return F(start+minimum, scale*N)


def subset_low(bounds, retained, joint):
    """Second route. Preserve the identity of each subset and add one fault at a time."""
    ranks = [min(ub, retained)-len(ids) for ub, ids in zip(bounds, INDICES)]
    for t in reversed(range(ALL)):
        ranks[t] = min([ranks[t]]+[ranks[t | 1 << i] for i in INDICES[ALL ^ t]])
    require(ranks[0] == 0 and ranks[-1] == retained-N, 'Bad rank')
    dp = [F(0)]
    for t in range(1, ALL+1):
        candidates = []
        for i in INDICES[t]:
            smaller = t ^ (1 << i)
            count = 1 + ranks[t]-ranks[smaller]
            candidates.append(dp[smaller]+F(count, count+joint[i]))
        dp.append(min(candidates))
    return dp[-1]/N


def upper(joint):
    # Ignore cell limits, allocate 58 extra counts. Check the same relaxation
    # by integer dynamic programming and by descending marginal gains.
    dp = {0: F(0)}
    gains = []
    for j in joint:
        row = [F(i, i+j) for i in range(1, 60)]
        gains.extend(y-x for x, y in zip(row, row[1:]))
        dp = {k: max(p+row[k-i] for i, p in dp.items() if i <= k) for k in range(59)}
    answer = dp[58]/N
    require(answer == mean([1]*N, joint)+sum(sorted(gains, reverse=True)[:58])/N, 'Upper mismatch')
    return answer


def calculate():
    j, rooms, totals, envelope = inputs()
    bounds = subset_limits(rooms, totals)
    require([max(b for b, ids in zip(bounds, INDICES) if len(ids) == k)
             for k in range(N+1)] == envelope, 'Subset checks disagree')
    for x in (LOW, LOW_ALT, HIGH, THREE, UNCOVERED):
        require(can_fill(rooms, totals, x), 'Synthetic totals cannot be filled')
        require(all(sum(x[i] for i in ids) <= b for ids, b in zip(INDICES, bounds)), 'Cut failed')
    require(not can_fill(rooms, totals, (59,)+(1,)*10), 'Impossible example accepted')
    require(min(a+b for a, b in zip(UNCOVERED, j)) == 0, 'Missing zero denominator')
    require(upper(j) == mean(HIGH, j), 'Upper not attained')
    require(envelope[2]+sum(j) < 69, 'Two-majority exclusion failed')
    for x, n in ((THREE, 3), (HIGH, 11)):
        require(sum(s > both for s, both in zip(x, j)) == n, 'Majority check failed')
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['removed_splits', 'retained_splits', 'mean_floor_exact',
                     'mean_floor_pct', 'above_half_guaranteed'])
    for removed in range(10):
        retained = 69-removed
        lo = permute_low(envelope, retained, j)
        require(subset_low(bounds, retained, j) == lo, 'Lower methods disagree')
        # Each lower bound is reached by deleting from a feasible construction.
        x = list(LOW if removed < 5 else LOW_ALT)
        from_second = min(2, removed) if removed < 5 else removed-5
        x[1] -= from_second
        x[7] -= removed-from_second
        require(sum(x) == retained and min(x) == 1 and mean(x, j) == lo, 'Floor not attained')
        require((lo > F(1, 2)) == (removed < 8), 'Unexpected crossover')
        writer.writerow([removed, retained, str(lo), f'{float(100*lo):.4f}', int(lo > F(1, 2))])
    print('Equal-fault mean:', mean(LOW, j), 'to', mean(HIGH, j), '· strict majorities: 3 to 11')
    return out.getvalue().encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = calculate()
    path = HERE/'sensitivity.csv'
    if args.write:
        path.write_bytes(result)
    require(result == path.read_bytes(), 'Changed sensitivity table')
    print('Verified the 10 lower bounds and the eight-removal crossover.')
