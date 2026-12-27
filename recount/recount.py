"""Offline reconstruction of published aggregate rates, using integer arithmetic."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "inputs" / "published.json"
DIGEST = "5eb31ddf1872c4e220853e020bdf5c05d5882a270264e09bcbeefad9b9070fcc"
GROUPS = ("Ported", "Similar", "New")
CELLS = ("D", "M", "joint", "D_only", "M_only", "neither")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_input(path=INPUT):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == DIGEST, "Input differs from pinned public snapshot")
    return json.loads(raw)


def ratio(a, b, multiplier=100, places=4):
    if not b:
        return ""
    return str((Decimal(a) * multiplier / Decimal(b)).quantize(
        Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def invert(rate, n):
    """Enumerate counts printing as rate with nearest-tenth percentage rounding."""
    x = Decimal(rate)
    require(x.is_finite() and 0 <= x <= 100 and x.as_tuple().exponent == -1,
            f"Bad one-decimal percentage {rate}")
    t = int(x * 10)
    return [k for k in range(n+1) if (2*t-1)*n <= 2000*k < (2*t+1)*n]


def candidates(values, n):
    require(len(values) == 3 and n > 0, "Expected D, M, joint and positive denominator")
    result = []
    for d,m,j in itertools.product(*(invert(x, n) for x in values)):
        if max(0, d+m-n) <= j <= min(d,m):
            result.append((d,m,j,d-j,m-j,n-d-m+j))
    require(result, f"No feasible table for {values} over {n}")
    return result


def score_row(meta, label, rates, problems, trials):
    n = trials * problems
    options = candidates(rates, n)
    bounds = {}
    for key, values in zip(CELLS, zip(*options)):
        bounds[key+"_min"] = min(values)
        bounds[key+"_max"] = max(values)
    require(len(options) == 1, "Ambiguous counts. Do not impute a point estimate.")
    d,m,j,d_only,gap,neither = options[0]
    floor = max(0, m-d)
    cap = min(m, n-d)
    d_pct,m_pct,j_pct = map(Decimal,rates)
    return dict(**meta, group=label, table=3 if label == "All" else 4,
                problems=problems, n=n, D_pct=rates[0], M_pct=rates[1], joint_pct=rates[2],
                **dict(zip(CELLS, options[0])), feasible_tables=len(options),
                gap_share_M_pct=ratio(gap,m), gap_share_all_pct=ratio(gap,n),
                gap_share_M_from_rates_pct=ratio(m_pct-j_pct,m_pct),
                floor_from_rates_pct=ratio(max(0,m_pct-d_pct),m_pct),
                floor_M_only=floor, ceiling_M_only=cap, floor_pct=ratio(floor,m),
                ceiling_pct=ratio(cap,m), excess_over_floor=gap-floor,
                excess_over_floor_pp=ratio(gap-floor,m),
                problems_with_gap_min=(gap+trials-1)//trials,
                problems_with_gap_max=min(problems,gap), **bounds)


def sregym(paper):
    sizes, trials = paper["scenarios"], paper["trials"]
    require(sizes == [34,43,13] and trials == 3 and len(paper["rows"]) == 8, "Bad SREGym coverage")
    rows, checks, retries = [], [], []
    for i, row in enumerate(paper["rows"]):
        meta = {k: row[k] for k in ("agent","model","noise")}
        require(len(row["table4"]) == 3, "Missing Table 4 stratum")
        groups = [score_row(meta, label, rates, size, trials)
                  for label, rates, size in zip(GROUPS,row["table4"],sizes)]
        total = score_row(meta, "All", row["table3"], sum(sizes), trials)
        for key in CELLS:
            require(sum(r[key] for r in groups) == total[key], f"Table 4 vs 3 mismatch in {key}")
        # When strata are known, allocations must respect their individual capacities.
        for key in ("problems_with_gap_min", "problems_with_gap_max"):
            total[key] = sum(r[key] for r in groups)
        for r in groups + [total]:
            parts = groups if r is total else [r]
            r["floor_given_strata"] = sum(part["floor_M_only"] for part in parts)
            r["ceiling_given_strata"] = sum(part["ceiling_M_only"] for part in parts)
            r["floor_given_strata_pct"] = ratio(r["floor_given_strata"], r["M"])
            r["excess_given_strata"] = r["M_only"] - r["floor_given_strata"]
        rows.extend(groups + [total])
        d = total["D"]
        for k, (event,num,den) in enumerate([
                ("D",total["joint"],d), ("no_D",total["M_only"],total["n"]-d)]):
            observed = row["table5"][k]
            predicted = ratio(num,den,1,3)
            checks.append(dict(**meta, given=event, M_pass=num, denominator=den,
                               reconstructed=ratio(num,den,1,8), rounded=predicted,
                               published=observed, agrees=predicted==observed))
        if i < 4:
            a,b,c,e = row["table12"]
            retries.append(dict(**meta, attempts_D=a, attempts_no_D=b, reads_D=c, reads_no_D=e,
                                attempts_difference=Decimal(b)-Decimal(a),
                                reads_difference=Decimal(e)-Decimal(c)))
        else:
            require(row["table12"] is None, "Unexpected retry data")
    require(len(set((r["agent"],r["model"],r["noise"]) for r in rows))==8, "Duplicate row")
    mismatches = [(r["agent"],r["noise"],r["given"],r["rounded"],r["published"])
                  for r in checks if not r["agrees"]]
    require(mismatches == [("Claude Code",False,"D","0.837","0.836")], "Unexpected Table 5 check")
    return rows, checks, retries


def sweops(paper):
    result = []
    for row in paper["rows"]:
        neither,d,gap,j = row["cells"]
        require(all(type(x) is int and x>=0 for x in row["cells"]) and sum(row["cells"])==55,
                "Bad SWEOps Figure 7b")
        result.append(dict(agent=row["agent"],model=row["model"], tasks=55, neither=neither,
                           RCA_only=d, recovery_only=gap, both=j, recoveries=gap+j,
                           share_recoveries_pct=ratio(gap,gap+j), share_tasks_pct=ratio(gap,55)))
    require(len(result)==2, "Missing SWEOps configuration")
    return result


def leaderboard(snapshot, rows):
    out = []
    for board in snapshot["boards"]:
        for pos,r in enumerate(board["entries"],1):
            d,m,j = [Decimal(str(r[k])) for k in ("diagPct","mitPct","e2ePct")]
            require(0<=j<=min(d,m)<=max(d,m)<=100 and d+m-j<=Decimal("100.15"), "Invalid board rates")
            matched = any(a["group"]=="All" and all(r[k]==a[k] for k in ("agent","model","noise"))
                          and (d,m,j)==tuple(Decimal(a[k]) for k in ("D_pct","M_pct","joint_pct"))
                          for a in rows)
            out.append(dict(board=board["id"], source_position=pos,agent=r["agent"], model=r["model"],
                            noise=r["noise"], third_party_mark=r["third_party_mark"],
                            D_pct=f"{d:.1f}", M_pct=f"{m:.1f}", joint_pct=f"{j:.1f}",
                            gap_share_M_from_rates_pct=ratio(m-j,m),
                            floor_from_rates_pct=ratio(max(0,m-d),m),
                            same_labels_and_rates_as_table3=matched))
    return out


def leaderboard_groups(entries):
    """Use the public toggle settings, without pooling across environments."""
    for board, noise in sorted({(r["board"], r["noise"]) for r in entries}):
        subset = [r for r in entries if r["board"] == board and r["noise"] == noise]
        shares = [Decimal(r["gap_share_M_from_rates_pct"]) for r in subset]
        yield dict(
            board=board, noise=noise, entries=len(subset),
            third_party_marks=sum(r["third_party_mark"] for r in subset),
            table3_matches=sum(r["same_labels_and_rates_as_table3"] for r in subset),
            all_rates_100=sum(r["joint_pct"] == "100.0" for r in subset),
            zero_displayed_gap=sum(x == 0 for x in shares),
            positive_through_10_pct=sum(0 < x <= 10 for x in shares),
            above_10_below_15_pct=sum(10 < x < 15 for x in shares),
            at_least_15_pct=sum(15 <= x for x in shares),
            minimum_pct=min(shares), maximum_pct=max(shares))


def strata(rows):
    for label in GROUPS+("All",):
        group = [r for r in rows if r["group"]==label]
        totals = {k:sum(x[k] for x in group) for k in ("n",)+CELLS}
        shares = [Decimal(x["gap_share_M_pct"]) for x in group]
        subgroups = GROUPS if label == "All" else [label]
        blocks = [[r for r in rows if r["group"] == g] for g in subgroups]
        # Across configurations, overlap in problem identity is unobserved.
        lower = sum(max(r["problems_with_gap_min"] for r in block) for block in blocks)
        upper = sum(min(block[0]["problems"], sum(r["M_only"] for r in block))
                    for block in blocks)
        yield dict(
            group=label, **totals, pooled_gap_share_M_pct=ratio(totals["M_only"], totals["M"]),
            min_config_gap_share_M_pct=min(shares), max_config_gap_share_M_pct=max(shares),
            pooled_margin_floor=max(0, totals["M"]-totals["D"]),
            floor_summed_over_configs=sum(x["floor_M_only"] for x in group),
            floor_summed_over_configs_and_groups=sum(x["floor_given_strata"] for x in group),
            min_distinct_problems=lower, max_distinct_problems=upper)


def generate(data):
    rows, checks, retries = sregym(data["sregym"])
    entries = leaderboard(data["leaderboard"], rows)
    return dict(sregym=rows, strata=list(strata(rows)), table5=checks, table12=retries,
                sweops=sweops(data["sweops"]), leaderboard=entries,
                leaderboard_summary=list(leaderboard_groups(entries)))


def serialize(rows):
    f = io.StringIO()
    writer = csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode("utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="compare with committed CSVs without writing")
    args=parser.parse_args()
    reports=generate(load_input())
    for name,rows in reports.items():
        path = ROOT / "results" / (name+".csv")
        encoded = serialize(rows)
        if args.check:
            require(path.read_bytes()==encoded, f"Output differs: {path.name}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(encoded)
    r=reports["strata"][-1]
    print(f'SREGym v4: {r["M_only"]} of {r["M"]} mitigation passes without a passing initial diagnosis.')
    print('One Table 5 discrepancy retained. See results/table5.csv.')


if __name__=="__main__":
    try:
        main()
    except (OSError,KeyError,ValueError) as exc:
        sys.exit(f"Recount failed: {exc}")
