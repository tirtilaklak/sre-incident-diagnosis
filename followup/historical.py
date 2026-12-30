"""Reconcile de-identified joint counts with the original SREGym New group."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from decimal import Decimal
from itertools import combinations
from pathlib import Path

from study import HERE, ROOT, PAIR, cohort, require

HEADER = ("problem_id", "configuration", "grader_revision", "n", "both",
          "diagnosis_only", "mitigation_only", "neither")
AGENTS = {("Claude Code", "Claude Sonnet 4.6"): "claude", ("Codex", "GPT-5.4"): "codex",
          ("Stratus", "Claude Sonnet 4.6"): "stratus_s", ("Stratus", "Kimi K2.5"): "stratus_k"}


def pinned(name, digest):
    raw = (ROOT / name).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, f"Changed public input {name}")
    return raw.decode("utf-8")


def recover(rate):
    # A printed percentage is within half a tenth of the exact rate. No ties for n=39.
    valid = [k for k in range(40) if abs(100 * k - 39 * Decimal(rate)) < 39 * Decimal(".05")]
    require(len(valid) == 1, "Table 4 rate has no unique numerator")
    return valid[0]


def public():
    figures = pinned("bounds/joint.csv",
                     "8496c5fbf0ce79c669727360dedfdaddfb74fc0283383c4de1441c0a31121a53")
    table = pinned("recount/inputs/published.json",
                   "5eb31ddf1872c4e220853e020bdf5c05d5882a270264e09bcbeefad9b9070fcc")
    ids = cohort()
    cells = {r["problem_id"]: r for r in csv.DictReader(io.StringIO(figures))}
    margins, joint = {}, {}
    for r in json.loads(table)["sregym"]["rows"]:
        c = AGENTS[r["agent"], r["model"]] + ("_noisy" if r["noise"] else "_clean")
        d, m, j = map(recover, r["table4"][2])
        margins[c] = (j, d - j, m - j, 39 - d - m + j)
        joint[c] = {p: int(cells[p][c]) for p in ids}
        require(min(margins[c]) >= 0 and sum(joint[c].values()) == j, "Table and figures disagree")
    require(len(margins) == 8 and tuple(map(sum, zip(*margins.values()))) == (63, 27, 72, 150),
            "Unexpected public totals")
    return margins, joint


def concentration(strata):
    """For each possible eleven total, maximize the count on a specified subset.

    Each stratum gives (mitigation-only total, pair room, subset room, remaining room).
    For each pooled total keep only the best subset count. Future strata are disjoint.
    """
    best = {0: 0}
    for total, pair, subset, rest in strata:
        following = {}
        for k in range(max(0, total - pair), min(total, subset + rest) + 1):
            for old, count in best.items():
                following[old + k] = max(following.get(old + k, 0), count + min(subset, k))
        best = following
    return best


def frontier(margins, joint):
    others = sorted(set(next(iter(joint.values()))) - PAIR)
    maxima = []
    six_sets = Counter()
    for size in range(len(others) + 1):
        peak = Counter()
        for subset in combinations(others, size):
            strata = []
            for c, row in joint.items():
                room = sum(3 - row[p] for p in subset)
                pair = sum(3 - row[p] for p in PAIR)
                strata.append((margins[c][2], pair, room, 39 - margins[c][0] - pair - room))
            for k, value in concentration(strata).items():
                peak[k] = max(peak[k], value)
                if size == 6 and value == k:
                    six_sets[k] += 1
        require(set(peak) == set(range(64, 73)), "Historical range changed")
        maxima.append(peak)
    for k in range(64, 73):
        yield [k, *[row[k] for row in maxima], six_sets[k]]


def check_counts(stream, revision, partial=False):
    """Condition the bounds on supplied counts. Never include source text in errors."""
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", revision or ""),
            "Specify the independently documented grader revision")
    margins, joint = public()
    expected = {(p, c) for c in joint for p in joint[c]}
    records = {}
    rows = csv.reader(stream, strict=True)
    require(next(rows, None) == list(HEADER), "Wrong header")
    for line, row in enumerate(rows, 2):
        require(len(row) == len(HEADER), f"Row {line} has the wrong width")
        p, c, rev, n, *values = row
        require((p, c) in expected and (p, c) not in records,
                f"Row {line} has a duplicate or unknown key")
        require(rev == revision, f"Row {line} has a different grader revision")
        require(n == "3" and all(x in {"0", "1", "2", "3"} for x in values),
                f"Row {line} needs four integer counts and n=3")
        counts = tuple(map(int, values))
        require(sum(counts) == 3, f"Row {line} counts disagree with the denominator")
        require(counts[0] == joint[c][p], f"Row {line} disagrees with the figure")
        records[p, c] = counts
    require(records and (partial or records.keys() == expected), "Incomplete coverage")
    low = high = known = 0
    for c, row in joint.items():
        missing = {p: 3 - j for p, j in row.items() if (p, c) not in records}
        remaining = [v - sum(records[p, c][i] for p in row if (p, c) in records)
                     for i, v in enumerate(margins[c])]
        require(min(remaining) >= 0 and sum(remaining[1:]) == sum(missing.values()),
                f"Counts incompatible with Table 4 in {c}")
        pair = sum(v for p, v in missing.items() if p in PAIR)
        low += max(0, remaining[2] - pair)
        high += min(remaining[2], sum(missing.values()) - pair)
        known += sum(records[p, c][2] for p in row if p not in PAIR and (p, c) in records)
    require(64 <= low + known <= high + known <= 72, "Outside the historical bounds")
    distinct = None
    if records.keys() == expected:
        distinct = len({p for (p, _), counts in records.items() if p not in PAIR and counts[2]})
        require(6 <= distinct <= 11, "Outside the historical support bounds")
    return len(records), low + known, high + known, distinct


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate the public concentration table")
    mode.add_argument("--counts", type=Path, help="local de-identified CSV")
    parser.add_argument("--grader-revision", help="expected historical revision")
    parser.add_argument("--partial", action="store_true", help="allow incomplete coverage explicitly")
    args = parser.parse_args()
    if args.counts:
        try:
            with args.counts.open(encoding="utf-8-sig", newline="") as stream:
                n, low, high, distinct = check_counts(stream, args.grader_revision, args.partial)
        except (OSError, csv.Error, UnicodeError):
            parser.error("Cannot read UTF-8 CSV. Check the local export.")
        except ValueError as exc:
            parser.error(f"{exc}. Reconcile the version, roster and denominators before reporting.")
        print(f"{n}/104 cells. " + ("Complete." if n == 104 else "Partial, conditional on public totals."))
        result = str(low) if low == high else f"{low} to {high}"
        print(f"Other eleven, mitigation only: {result} of 72.")
        if distinct is not None:
            print(f"Faults with at least one such pass: {distinct} of 11.")
        return
    if args.partial or args.grader_revision is not None:
        parser.error("Supply --counts to check local counts")
    rows = list(frontier(*public()))
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["eleven_total", *[f"max_on_{k}" for k in range(12)], "six_sets_covering_all"])
    writer.writerows(rows)
    output = HERE / "concentration.csv"
    data = buf.getvalue().encode()
    if args.write:
        output.write_bytes(data)
    require(output.read_bytes() == data, "Concentration table changed")
    print("Public bounds verified across all 2,048 subsets. No original records used.")


if __name__ == "__main__":
    main()
