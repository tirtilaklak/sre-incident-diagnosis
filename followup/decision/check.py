"""Do the two groups differ within configurations? Exact public-margin analysis."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from historical import public, PAIR, require


def choices(margins, cells):
    joint, d, m, other = margins
    a, b = sum(cells[k] for k in PAIR), sum(cells[k] for k in cells if k not in PAIR)
    require(joint == a+b and sum(margins) == 39, "Bad margin")
    lower, upper = max(0, m-(33-b)), min(m, 6-a)
    # Independent check. Assign three remaining labels directly to the pair.
    feasible = {x for x in range(m+1) for y in range(d+1) for z in range(other+1)
                if x+y+z+a == 6 and (m-x)+(d-y)+(other-z)+b == 33}
    require(feasible == set(range(lower, upper+1)) and feasible, "Feasibility")
    out = {}
    for x in sorted(feasible):
        out[x] = (F(m-x,b+m-x)-F(x,a+x)) if (a+x)*(b+m-x) else None
    return out


def span(values):
    numbers = [v for v in values if v is not None]
    return [str(min(numbers)),str(max(numbers))] if numbers else []


def analyze(pool=None):
    margins, joint = public()
    groups = sorted(margins)
    by = {c:choices(margins[c], joint[c]) for c in groups}
    possible = [xs for xs in product(*by.values()) if pool is None or sum(xs) == pool]
    require(possible, 'Infeasible pooled split')
    details = {}
    for i,c in enumerate(groups):
        support = sorted({xs[i] for xs in possible})
        gaps = [by[c][x] for x in support]
        details[c] = dict(pair_mitigation_only=support, undefined_possible=None in gaps,
                          gap=span(gaps))
    # Same set of configurations for every equal-weight comparison.
    common = [i for i,c in enumerate(groups) if not details[c]['undefined_possible']]
    means, positives, missing, witness = [], [], [], {}
    for xs in possible:
        all_gaps = [by[c][x] for c,x in zip(groups,xs)]
        selected = [all_gaps[i] for i in common]
        avg = sum(selected,F(0))/len(common)
        means.append(avg)
        witness.setdefault(avg,dict(zip(groups,xs)))
        positives.append(sum(g is not None and g>0 for g in all_gaps))
        missing.append(all_gaps.count(None))
    return dict(vectors=len(possible), configurations=details, common=[groups[i] for i in common],
                equal_weight_gap=span(means), positive_rows=span(positives),
                undefined_rows=span(missing), examples_at_limits=[witness[min(means)],witness[max(means)]])


def run():
    margins, cells = public()
    first = analyze()
    second = analyze(3)
    # Negative control. Reverse the pattern in a constructed feasible configuration.
    c = next(iter(cells))
    fabricated = {k:0 if k in PAIR else 1 for k in cells[c]}
    require(choices((11,0,2,26),fabricated)[2] == -1, "Reversal not detected")
    require(choices((11,0,2,26),fabricated)[0] is None, "Missing denominator")
    try:
        analyze(9)
    except ValueError:
        pass
    else:
        raise ValueError('Impossible split admitted')
    return dict(public_only=first,assuming_reported_split=second)


if __name__ == '__main__':
    result = run()
    path = HERE / 'bounds.json'
    if sys.argv[1:] == ['--write']:
        path.write_text(json.dumps(result,indent=2)+'\n')
    require(json.loads(path.read_text()) == result, 'Saved bounds disagree')
    for name,r in result.items():
        print(name, r['vectors'], r['positive_rows'], r['undefined_rows'],
              [round(float(F(x))*100,3) for x in r['equal_weight_gap']])
