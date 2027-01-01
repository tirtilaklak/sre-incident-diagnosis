"""Offline checks for the checkout example and the next SREGym comparison."""
import argparse
import csv
import hashlib
import io
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COMMIT = "8e993d4020eb611d13e1e1f254bb837714792316"
MAP_SHA256 = "2b99654319993b35199677280d5c81f8b95d441b1f0dca6690b1e1306546c9db"
PAIR = {"faulty_image_correlated", "update_incompatible_correlated"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cohort():
    """Define the comparison using injector and grader code only."""
    source = (ROOT / "oracles/v1.csv").read_bytes()
    require(hashlib.sha256(source).hexdigest() == MAP_SHA256, "Grader map changed")
    rows = [r for r in csv.DictReader(io.StringIO(source.decode()))
            if r["group"] == "New Failures"]
    require(len(rows) == 13 and all(r["commit"] == COMMIT for r in rows),
            "Unexpected roster or source version")
    groups = {}
    for r in rows:
        image = (r["checks"] == "IncorrectImageMitigationOracle"
                 and r["injector_refs"] == "sregym/generators/fault/inject_app.py#L357-L372")
        groups[r["problem_id"]] = "pair" if image else "eleven"
    require(len(groups) == 13 and {k for k in groups if groups[k] == "pair"} == PAIR,
            "Fault definition changed")
    return groups


def parse_attempts(file):
    reader = csv.DictReader(file, strict=True)
    required = "configuration commit noise problem_id attempt initial_diagnosis mitigation".split()
    require(reader.fieldnames == required, "Unexpected or duplicate header")
    for row in reader:
        require(None not in row and None not in row.values(), "Unexpected record width")
        yield row


def score(rows):
    """Require all scheduled attempts in one clean configuration."""
    groups = cohort()
    pending = {(pid, str(i)) for pid in groups for i in (1, 2, 3)}
    configs = set()
    counts = {"pair": [0, 0], "eleven": [0, 0]}
    for r in rows:
        key = r["problem_id"], r["attempt"]
        require(key in pending, f"Duplicate or unknown attempt {key}")
        pending.remove(key)
        require(r["commit"] == COMMIT and r["noise"] == "0", "Wrong version or noise")
        require((r["configuration"] or "").strip(), "Missing configuration")
        configs.add(r["configuration"])
        d, m = r["initial_diagnosis"], r["mitigation"]
        require(d in ("0", "1") and m in ("0", "1"), "Missing or invalid grade")
        if m == "1":
            count = counts[groups[key[0]]]
            count[0] += int(d == "0")
            count[1] += 1
    require(not pending, f"Missing {len(pending)} attempts")
    require(len(configs) == 1, "Expected one configuration")
    gap = None
    if all(n for _, n in counts.values()):
        gap = Fraction(*counts["eleven"]) - Fraction(*counts["pair"])
    return counts, gap


def rates():
    """Invert Table 3 and compare two orders of rounding against Table 5."""
    source = json.loads((ROOT / "recount/inputs/published.json").read_text())["sregym"]
    n = 270

    def recover(pct):
        choices = [k for k in range(n + 1) if abs(100 * k - pct * n) < Decimal("0.05") * n]
        require(len(choices) == 1, "Percentage has no unique count")
        return Decimal(choices[0])

    for row in source["rows"]:
        a, b, c = map(Decimal, row["table3"])
        d, m, j = map(recover, (a, b, c))
        for i, (label, num, den, displayed) in enumerate([
            ("D", j, d, c / a),
            ("no_D", m - j, n - d, (b - c) / (100 - a)),
        ]):
            yield (row["agent"], row["model"], row["noise"], label, num, den,
                   f"{num / den:.3f}", f"{displayed:.3f}", row["table5"][i])


def replay(stable_key, retries=20):
    """Synthetic processor. A repeated key returns the existing capture."""
    require(0 <= retries <= 20, "Expected 0 to 20 retries")
    ledger = {}
    for order in range(20):
        for attempt in range(1 + int(order < retries)):
            key = (order, 0 if stable_key else attempt)
            ledger.setdefault(key, order)
    return [list(ledger.values()).count(order) for order in range(20)]


def timeline():
    # Seconds on one clock. Capture notices arrive after the first action.
    yield 0, 1, "screen", "Order A17 shows payment failed after a timeout."
    yield 0, 35, "processor", "Order A17 captured as C101."
    yield 4, 5, "retry", "The customer tries A17 again and receives a receipt."
    yield 4, 36, "processor", "Order A17 captured as C102."
    yield 10, 10, "diagnosis", "The first request timed out before capture."
    yield 15, 15, "action", "Pause new checkouts."
    yield 30, 30, "health", "The status endpoint responds with HTTP 200."
    yield 40, 40, "revision", "The retry created a second capture for the same order."
    yield 45, 45, "decision", "Hold. Test a retry on an isolated copy."
    for t, stable_key in [(50, False), (80, True)]:
        if stable_key:
            yield 70, 70, "action", "Reuse one payment key per order across retries."
        values = replay(stable_key)
        result = "Pass" if values == [1] * 20 else "Fail"
        yield t, t + 10, "replay", f"{sum(values)} captures for 20 orders. {result}."


def visible(events, second):
    return sorted((e for e in events if e[1] <= second), key=lambda e: e[1])


def tables():
    events = list(timeline())
    require(all(0 <= t <= seen for t, seen, _, _ in events), "Impossible observation time")
    require([t for t, _, _, _ in events] == sorted(e[0] for e in events), "Out of order")
    yield "timeline.csv", ("event_s", "visible_s", "kind", "observation"), events
    yield "table5.csv", ("agent", "model", "noise", "condition", "numerator", "denominator",
                         "counts", "displayed_percentages", "published"), list(rates())
    yield "cohort.csv", ("problem_id", "group"), sorted(cohort().items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="rebuild the three checked tables")
    mode.add_argument("--at", type=int, help="show only observations available by this second")
    mode.add_argument("--score", type=Path, help="score a future complete CSV submission")
    args = parser.parse_args()
    if args.at is not None:
        for _, seen, kind, detail in visible(timeline(), args.at):
            print(f"+{seen:02d}s  {kind:10} {detail}")
        return
    if args.score:
        with args.score.open(encoding="utf-8", newline="") as file:
            counts, gap = score(parse_attempts(file))
        for group, (x, n) in counts.items():
            print(group, f"{x}/{n}" if n else "undefined (no passing mitigations)")
        print("Difference in shares", gap if gap is not None else "undefined")
        return
    for name, header, rows in tables():
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows([header, *rows])
        data = buf.getvalue().encode()
        if args.write:
            (HERE / name).write_bytes(data)
        require((HERE / name).read_bytes() == data, f"{name} differs")
        print(name, len(rows), "rows verified")


if __name__ == "__main__":
    main()
