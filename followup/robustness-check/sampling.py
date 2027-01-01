"""Exact sensitivity to choosing SREGym faults with unequal probabilities.

This script uses public aggregate constraints. Candidate allocations serve
as mathematical certificates only. It emits no estimates of fault counts.
"""
import argparse
import csv
import hashlib
import io
import sys
from fractions import Fraction as F
from itertools import permutations
from math import lcm, perm
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import ALL, INDICES, N, can_fill, inputs, require, subset_limits

PLAN = '8ac5254860ab1377e1a47d05259139dd5a6c48b8b9031783707a74ce64100157'
GRID = tuple(map(F, ['1', '1.1', '1.25', '1.5', '2', '3']))


def profiles(joint, limits, scale):
    """Use only the largest permitted total for each subset size."""
    capped = [min(c, 69 - N + k) for k, c in enumerate(limits)]
    x = [b - a for a, b in zip(capped, capped[1:])]
    require(x == [22, 17, 13, 8, 3, 1, 1, 1, 1, 1, 1], 'Check concentration limits')
    costs = {s: [s * scale // (s + j) for j in joint] for s in set(x)}
    unique = set()
    larger = [s for s in x if s > 1]
    count = 0
    for positions in permutations(range(N), len(larger)):
        terms = costs[1].copy()
        for i, s in zip(positions, larger):
            terms[i] = costs[s][i]
        unique.add(tuple(sorted(terms)))
        count += 1
    require(count == perm(N, len(larger)) == 55440, 'Not all placements checked')
    return unique


def ties(rows, scale):
    """For each row, solve the ratio and the probability transfer for a tie."""
    ratios, moves = [], []
    for row in rows:
        extra = sum(row) - N * scale // 2
        require(extra > 0 and row[-1] == scale, 'Uniform majority and sure donor required')
        deficit = sum(max(0, scale // 2 - x) for x in row)
        if deficit:
            ratios.append(1 + F(extra, deficit))
            moves.append(F(extra, N * (scale - row[0])))
    ratio, moved = min(ratios), min(moves)
    require(0 < moved < F(1, N), 'One donor may lack enough mass')
    return ratio, moved


def lowest(row, scale, ratio):
    """Give maximum weight to a prefix of the sorted rates."""
    require(ratio >= 1 and tuple(sorted(row)) == tuple(row), 'Invalid ratio or unsorted rates')
    n = len(row)
    total = sum(row)
    d, f = ratio.denominator, ratio.numerator - ratio.denominator
    best_num, best_den = total, n
    prefix = 0
    for k, value in enumerate(row, 1):
        prefix += value
        a, b = total * d + prefix * f, n * d + k * f
        if a * best_den < best_num * b:
            best_num, best_den = a, b
    return F(best_num, scale * best_den)


def edges(joint, rooms, totals, scale):
    """Independently use capacities of every named subset, without the profile."""
    caps = subset_limits(rooms, totals)
    rank = [c - len(indices) for c, indices in zip(caps, INDICES)]
    for t in reversed(range(ALL)):
        rank[t] = min([rank[t]] + [rank[t | (1 << i)] for i in INDICES[ALL ^ t]])
    require(rank[0] == 0 and rank[ALL] == 69 - N, 'Inconsistent total')
    steps = [[] for _ in rank]
    for t, indices in enumerate(INDICES):
        for i in indices:
            prev = t ^ (1 << i)
            s = 1 + rank[t] - rank[prev]
            require(1 <= s <= 22 and scale % (s + joint[i]) == 0, 'Invalid increment')
            steps[t].append((prev, i, s, scale * s // (s + joint[i])))
    return steps


def minimize(steps, cost, tickets=None):
    """Minimize additive cost on prefix assignments, retaining a certificate."""
    if tickets is None:
        tickets = [1] * N
    dist, choices = [0], [None]
    for options in steps[1:]:
        value, prev, i, s = min((dist[p] + tickets[i] * cost[k], p, i, n) for p, i, n, k in options)
        dist.append(value)
        choices.append((prev, i, s))
    result = [0] * N
    state = ALL
    while state:
        state, i, s = choices[state]
        result[i] = s
    return dist[-1], result


def verify_mix(steps, data, scale, ratio, q):
    # At a proposed floor q, use the largest weight for each below-q rate.
    joint, rooms, totals = data
    cost = {}
    for group in steps:
        for _, _, _, k in group:
            v = k * q.denominator - q.numerator * scale
            cost[k] = v * (ratio.numerator if v < 0 else ratio.denominator)
    value, x = minimize(steps, cost)
    require(value == 0, 'The identity-aware lower bound differs')
    require(min(x) >= 1 and can_fill(rooms, totals, x), 'Infeasible ratio certificate')
    rates = [F(n, n + j) for n, j in zip(x, joint)]
    weights = [ratio if p < q else F(1) for p in rates]
    require(sum(p * w for p, w in zip(rates, weights)) == q * sum(weights),
            'A feasible allocation does not reach the floor')


def verify_move(steps, data, scale, moved):
    """Minimize uniform mean plus moved times the minimum rate, minus moved."""
    joint, rooms, totals = data
    a, b = moved.numerator, moved.denominator
    # State 0 uses equal weights only. State 1 has chosen one recipient
    # for a probability transfer. The donor always has rate 1.
    plain, with_extra = [0], [None]
    back = [(None, None)]
    for opts in steps[1:]:
        f = min((plain[p] + k * b, p, i, s, 0) for p, i, s, k in opts)
        g = min([(plain[p] + k * (b + a * N), p, i, s, 0) for p, i, s, k in opts]
                + [(with_extra[p] + k * b, p, i, s, 1) for p, i, s, k in opts if p])
        plain.append(f[0])
        with_extra.append(g[0])
        back.append((f[1:], g[1:]))
    require(2 * with_extra[-1] == N * scale * (b + 2 * a), 'Transfer bound differs')
    t, flag, x = ALL, 1, [0] * N
    while t:
        t, i, s, flag = back[t][flag]
        x[i] = s
    require(min(x) >= 1 and can_fill(rooms, totals, x), 'Infeasible transfer certificate')
    rates = [F(n, n + j) for n, j in zip(x, joint)]
    weights = [F(1, N)] * N
    weights[rates.index(min(rates))] += moved
    weights[rates.index(max(rates))] -= moved
    require(min(weights) > 0 and sum(weights) == 1, 'Invalid review mix')
    require(sum(abs(w - F(1, N)) for w in weights) == 2 * moved, 'Wrong transfer')
    require(sum(w * p for w, p in zip(weights, rates)) == F(1, 2), 'Tie not attained')


def order():
    from historical import PAIR, public
    _, joint = public()
    return sorted(set(next(iter(joint.values()))) - PAIR)


def fixed_mix(tickets):
    """Certify the minimum for one supplied selection policy."""
    require(len(tickets) == N and all(type(n) is int and n >= 0 for n in tickets)
            and sum(tickets) > 0, 'Supply eleven nonnegative whole counts with a positive total')
    joint, rooms, totals, _ = inputs()
    scale = lcm(*range(1, 23 + max(joint)))
    steps = edges(joint, rooms, totals, scale)
    raw = {k: k for group in steps for _, _, _, k in group}
    value, x = minimize(steps, raw, tickets)
    require(min(x) >= 1 and can_fill(rooms, totals, x), 'Unable to certify this mix')
    q = F(value, scale * sum(tickets))
    require(sum(w * F(n, n + j) for w, n, j in zip(tickets, x, joint))
            == q * sum(tickets), 'Certificate disagrees with the calculated mean')
    return q


def policy(joint, high):
    target = sorted(range(N), key=lambda i: -joint[i] if high else joint[i])[:6]
    return [2 + int(i in target) for i in range(N)]


def render():
    require(hashlib.sha256((HERE / 'sampling-plan.md').read_bytes()).hexdigest() == PLAN,
            'Sampling plan changed')
    joint, rooms, totals, envelope = inputs()
    require(joint.count(0) == 2 and sum(joint) == 24 and F(69, 69 + sum(joint)) == F(23, 31),
            'Recheck published margins and pooled rate')
    scale = lcm(*range(1, 23 + max(joint)))
    rows = profiles(joint, envelope, scale)
    data = joint, rooms, totals
    steps = edges(*data, scale)
    critical, moved = ties(rows, scale)
    require(critical == F(2605, 1983) and moved == F(547, 11088), 'Boundary changed')
    text = io.StringIO()
    out = csv.writer(text, lineterminator='\n')
    out.writerow(['constraint', 'parameter_exact', 'floor_exact', 'floor_pct', 'strict_majority'])
    for r in sorted(GRID + (critical,)):
        q = min(lowest(row, scale, r) for row in rows)
        verify_mix(steps, data, scale, r, q)
        if r == 1:
            require(q == F(7477, 13860), 'Original equal-fault answer changed')
            omitted = (N * q - 1) / (N - 1)
        require((q > F(1, 2)) == (r < critical) and (q == F(1, 2)) == (r == critical),
                'Check strict boundary')
        out.writerow(['max_probability_ratio', r, q, f'{float(100*q):.5f}', int(q > F(1, 2))])
    verify_move(steps, data, scale, moved)
    out.writerow(['mass_moved_from_uniform', moved, '1/2', '50.00000', 0])
    require(omitted == F(6217, 12600), 'Omission floor differs')
    out.writerow(['omit_one_zero_joint_fault', 1, omitted, f'{float(100*omitted):.5f}', 0])
    return text.getvalue().encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--write', action='store_true')
    options.add_argument('--order', action='store_true', help='show fault order and example weights')
    options.add_argument('--tickets', type=int, nargs=N, metavar='COUNT',
                         help='one whole ticket count per fault in the order shown by --order')
    args = parser.parse_args()
    if args.order:
        joints = inputs()[0]
        print('Fault,Joint passes,More on high,More on low')
        for r in zip(order(), joints, policy(joints, True), policy(joints, False)):
            print(*r, sep=',')
        sys.exit(0)
    if args.tickets:
        try:
            q = fixed_mix(args.tickets)
        except ValueError as error:
            parser.error(str(error))
        print('Lowest chance of a failed initial diagnosis on one draw:', q,
              f'({float(100*q):.5f}%).')
        print('Strict majority guaranteed.' if q > F(1, 2) else 'A strict majority is not guaranteed.')
        sys.exit(0)
    table = render()
    path = HERE / 'sampling.csv'
    if args.write:
        path.write_bytes(table)
    require(path.read_bytes() == table, 'Changed sampling results')
    print('Verified seven sampling ratios, the probability transfer and one-fault omission.')
