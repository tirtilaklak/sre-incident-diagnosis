"""Compare the same eleven identifiers descriptively. Never merge different runs."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import io
from itertools import product
import json
from urllib.request import urlopen

from review import ROOT, fetch, grades, require, summarize, unpack

LEADERBOARD = ("https://raw.githubusercontent.com/SREGym/SREGym-website/"
               "3e1bc26527af5c67a0fc23f74931336043c55b05/lib/leaderboard-data.ts")
DIGEST = "595447a2e3a81007c811e8faf2d77f33e17bf3b2bf0fc77ea96644613542bf9a"
PAIR = {"faulty_image_correlated", "update_incompatible_correlated"}
LABELS = ("True", "False", "missing")


def rows(name):
    with (ROOT.parent / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def roster():
    cohort = rows("replication/cohort.csv")
    ids = {r["id"] for r in cohort}
    new = {r["id"] for r in cohort if r["group"] == "New"}
    require(len(ids) == len(cohort) == 90 and len(new) == 13 and PAIR <= new, "Invalid roster")
    return ids, new - PAIR


def rebuild():
    joined = unpack(fetch())
    cases, summary = summarize(joined)
    require(summary == json.loads((ROOT / "summary.json").read_text()), "Changed summary")
    require([{k: str(v) for k, v in r.items()} for r in cases] == rows("later/cases.csv"),
            "Changed cases")
    print("255 attempts paired, 252 exact diagnosis and receipt checks. All five case rows match.")
    ids, eleven = roster()
    found = {f for f, _ in joined}
    require(len(ids & found) == 70 and eleven <= found and PAIR-found == {"faulty_image_correlated"},
            "Changed MeldHQ overlap")
    result = []
    for key in sorted(joined):
        if key[0] in eleven:
            d, m = grades(joined[key][0])
            result.append(dict(problem_id=key[0], attempt=str(key[1]),
                               diagnosis=d or "missing", mitigation=m or "missing"))
    return result


def completion_bounds(flags):
    """Enumerate the feasible (split, mitigation pass) counts jointly."""
    states = {(0, 0)}
    for d, m in flags:
        require(d in LABELS and m in LABELS, "Malformed flag")
        options = [(True, False) if t == "missing" else (t == "True",) for t in (d, m)]
        states = {(s + int(y and not x), n + int(y))
                  for s, n in states for x, y in product(*options)}
    shares = {Fraction(s, n) for s, n in states if n}
    require(shares, "No defined share")
    return min(shares), max(shares)


def meld(shared):
    _, eleven = roster()
    keys = {(r["problem_id"], r["attempt"]) for r in shared}
    require(len(shared) == len(keys) and keys == set(product(eleven, ("1", "2", "3"))),
            "Missing, duplicate or non-overlapping attempts")
    counts = Counter((r["diagnosis"], r["mitigation"]) for r in shared)
    low, high = completion_bounds(counts.elements())
    split = counts["False", "True"]
    passed = split + counts["True", "True"]
    require(not counts["missing", "True"] and passed, "Revisit recorded-pass denominator")
    return dict(attempts=len(shared), diagnosis_by_mitigation={
        d: {m: counts[d, m] for m in LABELS} for d in LABELS},
        recorded_split=split, recorded_passes=passed, missing_mitigation=sum(counts[d, "missing"] for d in LABELS),
        missing_completion_range=[str(low), str(high)])


def radar(sources=False):
    row, = [r for r in rows("recount/results/leaderboard.csv")
            if r["agent"] == "Radar + Claude Code" and r["noise"] == "False"
            and r["board"] == "sregym-1120"]
    if sources:
        with urlopen(LEADERBOARD, timeout=45) as stream:
            data = stream.read(100_000)
        require(hashlib.sha256(data).hexdigest() == DIGEST, "Leaderboard hash mismatch")
        block = "\n".join(data.decode().splitlines()[62:80])
        for fragment in ('90 faults, three attempts each', 'agent: "Radar + Claude Code"',
                         'noise: false', f'model: "{row["model"]}"', f'diagPct: {row["D_pct"]},',
                         f'mitPct: {row["M_pct"]},', f'e2ePct: {row["joint_pct"]},'):
            require(fragment in block, "Radar context changed")
    ids, eleven = roster()
    total = 3 * len(ids)
    group = 3 * len(eleven)

    def unique(rate):
        candidates = [k for k in range(total+1) if abs(Fraction(100*k, total)-Fraction(rate)) < Fraction(1, 20)]
        require(len(candidates) == 1, "Rate inconsistent or ambiguous")
        return candidates[0]

    d, m, j = [unique(row[name]) for name in ("D_pct", "M_pct", "joint_pct")]
    require(max(0, m+d-total) <= j <= min(d, m) and m+group > total, "Infeasible margins")
    return dict(assumed_attempts=total, D=d, M=m, joint=j, at_most_split=m-j,
                at_least_mitigation=group-(total-m),
                upper_bound=str(Fraction(m-j, group-(total-m))))


def historical():
    r, = [v for v in rows("bounds/results/sensitivity.csv")
          if v["subset"] == "eleven" and v["condition"] == "clean"]
    j = int(r["joint"])
    return dict(attempts=int(r["n"]), joint=j, endpoints=[
        dict(split=x, mitigation=j+x) for x in (int(r["only_min"]), int(r["only_max"]))])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sources", action="store_true", help="refetch and verify the two pinned inputs")
    p.add_argument("--write", action="store_true", help="regenerate shared.csv and comparison.json")
    args = p.parse_args()
    if args.write and not args.sources:
        p.error("--write requires --sources")
    shared = rebuild() if args.sources else rows("later/shared.csv")
    result = dict(historical_clean=historical(), meldhq_1298=meld(shared),
                  radar_conditional=radar(args.sources))
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["problem_id", "attempt", "diagnosis", "mitigation"],
                       lineterminator="\n")
    w.writeheader()
    w.writerows(shared)
    for name, value in (("shared.csv", buf.getvalue()),
                        ("comparison.json", json.dumps(result, indent=2)+"\n")):
        file = ROOT / name
        if args.write:
            file.write_text(value, encoding="utf-8")
        require(file.read_bytes() == value.encode(), f"Changed comparison {name}")
    m = result["meldhq_1298"]
    print(f"MeldHQ among recorded passes {m['recorded_split']}/{m['recorded_passes']},",
          "completion sensitivity", *m["missing_completion_range"])
    print("Radar conditional upper bound", result["radar_conditional"]["upper_bound"])


if __name__ == "__main__":
    main()
