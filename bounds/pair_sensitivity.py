"""Measure what conditioning adds for every pair in SREGym's New group."""
import argparse
import csv
import io
from fractions import Fraction
from itertools import combinations, product
from analyze import KEYS, OUT, PAIR, check, read


def feasible(n, d, m, j):
    return min(j, d-j, m-j, n-d-m+j) >= 0


def possible(inside, outside, d, m, j, pair_joint):
    """Enumerate all 2x2 tables in the pair and require a valid complement."""
    values = {b-pair_joint for a, b in product(range(inside+1), repeat=2)
              if feasible(inside, a, b, pair_joint)
              and feasible(outside, d-a, m-b, j-pair_joint)}
    check(values, "Infeasible table")
    return values


def minimum(values, pair_joint, all_joint, all_only):
    # X can equal zero when the pair has no joint passes. Such an allocation
    # has no defined pair share. Never silently assign it a zero rate.
    differences = []
    for x in values:
        left = pair_joint + x
        right = all_joint + all_only - left
        if left and right:
            differences.append(Fraction(all_only-x, right) - Fraction(x, left))
    check(differences, "No defined comparison")
    return min(differences)


def pp(value):
    return f"{100*value.numerator/value.denominator:.6f}"


def calculate():
    ids = sorted(r["id"] for r in read("replication/cohort.csv") if r["group"] == "New")
    cells = {r["problem_id"]: r for r in read("bounds/joint.csv")}
    check(len(set(ids)) == len(ids) == 13 and set(ids) <= cells.keys(), "Wrong New roster")
    rates = [r for r in read("recount/results/sregym.csv") if r["group"] == "New"]
    strata = {}
    for row in rates:
        label = KEYS[row["agent"], row["model"]] + ("_clean" if row["noise"] == "False" else "_noisy")
        totals = tuple(int(row[k]) for k in ("D", "M", "joint"))
        check(label not in strata and int(row["n"]) == 39
              and sum(int(cells[f][label]) for f in ids) == totals[2], "Wrong stratum")
        strata[label] = totals
    d, m, j = map(sum, zip(*strata.values()))
    check(len(strata) == 8 and (d, m, j) == (90, 135, 63), "Unexpected totals")
    published = {(r["first"], r["second"]): r for r in read("bounds/results/all_pairs.csv")}
    results = []
    for pair in combinations(ids, 2):
        by_config, joint = {0}, 0
        for label, (diag, mit, both) in strata.items():
            count = sum(int(cells[f][label]) for f in pair)
            joint += count
            xs = possible(6, 33, diag, mit, both, count)
            by_config = {a+b for a, b in product(by_config, xs)}
        pooled = possible(48, 264, d, m, j, joint)
        check(by_config <= pooled, "Conditioning cannot expand the allocation set")
        old = published.pop(pair)
        check((joint, max(by_config), m-j-max(by_config), m-j-min(by_config)) ==
              tuple(int(old[k]) for k in ("pair_joint", "pair_M_only_max", "only_min", "only_max")),
              f"Published range changed for {pair}")
        a, b = (minimum(v, joint, j, m-j) for v in (pooled, by_config))
        results.append(dict(fault_one=pair[0], fault_two=pair[1], joint=joint,
                            pooled_upper=max(pooled), by_config_upper=max(by_config),
                            pooled_min_gap_pp=pp(a), by_config_min_gap_pp=pp(b),
                            gain_pp=pp(b-a), pooled_positive=int(a > 0),
                            by_config_positive=int(b > 0),
                            pooled_exact=str(a), by_config_exact=str(b), gain_exact=str(b-a),
                            zero_pair_denominator_possible=int(joint == 0 and 0 in by_config)))
    check(not published and len(results) == 78, "Incomplete pair comparison")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    rows = calculate()
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path = OUT / "pair_sensitivity.csv"
    if parser.parse_args().write:
        path.write_text(output.getvalue(), encoding="utf-8")
    check(path.read_bytes() == output.getvalue().encode(), "Pair sensitivity changed")
    selected, = [r for r in rows if {r["fault_one"], r["fault_two"]} == PAIR]
    print("Minimum outside minus inside gap (pp), pooled and conditioned, gain:",
          *(selected[k] for k in ("pooled_min_gap_pp", "by_config_min_gap_pp", "gain_pp")))
    print("Positive among 78 pairs:", *(sum(r[k] for r in rows)
          for k in ("pooled_positive", "by_config_positive")))


if __name__ == "__main__":
    main()
