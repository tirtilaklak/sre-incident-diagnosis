"""Enumerate possible directions, keeping all six reported kappas and agreements."""
import sys
from collections import Counter
from itertools import product
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from diagnosis import N, TABLE, BITS, possibilities, disagreements

if sum(1 for counts in product((0, 1), repeat=6) for _ in possibilities(counts)) != 8:
    raise ValueError("One-count perturbation at zero")
hist, = possibilities(tuple(disagreements()))
# A bit is disagreement with the expert. Each assignment below counts
# how many expert passes fell in each cell, without reconstructing records.
feasible = Counter()
for passes in product(*(range(n + 1) for n in hist)):
    margins = [sum(passes)]
    for j in range(3):
        margins.append(sum(n - p if bits[j] else p
                           for n, p, bits in zip(hist, passes, BITS, strict=True)))
    for i, j, agreement, printed in TABLE:
        a, b = margins[i], margins[j]
        expected = a * (N - b) + b * (N - a)
        numer = expected - (N - agreement) * N
        if not expected or not (2 * printed - 1) * expected <= 200 * numer < (2 * printed + 1) * expected:
            break
    else:
        pos = BITS.index((1, 1, 1))
        feasible[hist[pos] - passes[pos]] += 1
if dict(feasible) != {0: 869, 1: 939, 2: 960, 3: 939, 4: 869}:
    raise ValueError("Recheck the table")
print("Unanimous pass opposed by expert: feasible aggregate tables, not probabilities")
print(dict(sorted(feasible.items())))
