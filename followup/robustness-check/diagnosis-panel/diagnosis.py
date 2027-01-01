"""SREGym v4 Table 2, recovered aggregate disagreement counts. Offline Python 3.11."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

URL = "https://arxiv.org/pdf/2605.07161v4"
DIGEST = "3e99f9eb63ffac4580734f29042b2993c47183a78c2e7da5c9e6343f36f0f8b3"
N = 100

# Indices for the expert and three systems, respectively. Percentages are
# transcribed in Table 2 order, with kappa in hundredths.
NAMES = ("expert", "Sonnet-4.6", "GPT-5.4", "Kimi-K2.5")
TABLE = (
    (1, 0, 95, 90), (1, 2, 88, 76), (1, 3, 91, 82),
    (2, 3, 97, 94), (2, 0, 85, 70), (3, 0, 88, 76),
)
BITS = tuple(product((0, 1), repeat=3))


def disagreements():
    for _, _, agreement, _ in TABLE:
        counts = [i for i in range(N+1)
                  if (2*agreement-1)*N <= 200*i < (2*agreement+1)*N]
        if len(counts) != 1:
            raise ValueError("Reported agreement does not identify a unique count")
        yield N-counts[0]


def project(hist):
    """Return six pairwise disagreement counts in the published order."""
    return tuple(sum(n for bits, n in zip(BITS, hist, strict=True)
                     if (0, *bits)[i] != (0, *bits)[j]) for i, j, _, _ in TABLE)


def possibilities(dist):
    """All nonnegative integer 8-cell histograms under complete binary labels."""
    if len(dist) != 6 or any(type(d) is not int or d < 0 or d > N for d in dist):
        raise ValueError("Six counts from zero through N required")
    s, sg, sk, gk, g, k = dist
    twice = s+g-sg, s+k-sk, g+k-gk
    if any(x % 2 for x in twice):
        return
    a, b, c = (x//2 for x in twice)  # intersections, including any triple conflict
    for t in range(min(a,b,c)+1):
        hist = (N-s-g-k+a+b+c-t, k-b-c+t, g-a-c+t, c-t,
                s-a-b+t, b-t, a-t, t)
        if min(hist) < 0:
            continue
        if sum(hist) != N or project(hist) != tuple(dist):
            raise RuntimeError("Failed forward projection")
        yield hist


def matches_kappas(hist):
    """Check feasibility without assuming that any specific diagnosis passed.

    Each of the eight cells counts conflicts with the expert. Split that
    count in every possible way between expert pass and expert fail. This
    checks the six reported Cohen kappas with integer comparisons.
    """
    for yes in product(*(range(v+1) for v in hist)):
        totals = [sum(yes)]
        for j in range(3):
            totals.append(sum(n-y if bits[j] else y
                              for bits, n, y in zip(BITS, hist, yes, strict=True)))
        for i, j, agreement, k in TABLE:
            a, b = totals[i], totals[j]
            expected = N*(a+b)-2*a*b
            observed = (N-agreement)*N  # N=100. Each percent equals one item.
            if not expected or not ((2*k-1)*expected <= 200*(expected-observed)
                                    < (2*k+1)*expected):
                break
        else:
            return True
    return False


def measures(hist):
    result = dict.fromkeys(["all_models_agree", "all_models_differ_from_expert",
                            "split_models", "default_conflicts_on_splits",
                            "default_agrees_majority_differs",
                            "default_differs_majority_agrees",
                            "majority_conflicts", "majority_differs_from_kimi"], 0)
    for (s,g,k), count in zip(BITS, hist, strict=True):
        same = s == g == k
        vote = s+g+k >= 2
        result["all_models_agree"] += count*same
        result["all_models_differ_from_expert"] += count*(same and s == 1)
        result["split_models"] += count*(not same)
        result["default_conflicts_on_splits"] += count*(not same and s == 1)
        result["default_agrees_majority_differs"] += count*(s == 0 and vote)
        result["default_differs_majority_agrees"] += count*(s == 1 and not vote)
        result["majority_conflicts"] += count*vote
        result["majority_differs_from_kimi"] += count*(vote != bool(k))
    return result


def compute():
    dist = tuple(disagreements())
    candidates = list(possibilities(dist))
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one feasible histogram, found {len(candidates)}")
    hist, = candidates
    if not matches_kappas(hist):
        raise RuntimeError("Check transcription and definition of Cohen kappa")
    stress = [measures(v) for ds in product(*(range(max(0,d-1),min(N,d+1)+1) for d in dist))
              for v in possibilities(ds)]
    def span(values):
        return [min(values),max(values)]
    return {
        "source": URL, "sha256": DIGEST, "n": N,
        "disagreements": {f"{NAMES[i]} vs {NAMES[j]}": d
                          for (i,j,_,_), d in zip(TABLE, dist, strict=True)},
        "feasible_relative_histograms": len(candidates),
        "rounded_kappas_jointly_feasible": True,
        "conflicts_in_sonnet_gpt_kimi_order":
            {"".join(map(str,bits)):n for bits,n in zip(BITS,hist,strict=True)},
        **measures(hist),
        "stress_one_count_each_ignoring_kappas": {
            "feasible_histograms":len(stress),
            "unanimous_conflicts":span([v["all_models_differ_from_expert"] for v in stress]),
            "default_conflicts_on_splits":span([v["default_conflicts_on_splits"] for v in stress]),
            "extra_majority_conflicts_over_default":span([
                v["default_agrees_majority_differs"]-v["default_differs_majority_agrees"]
                for v in stress])
        }
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Optionally check a local PDF against the v4 hash.")
    args = parser.parse_args()
    if args.source and sha256(args.source.read_bytes()).hexdigest() != DIGEST:
        parser.error("PDF bytes differ from the source examined. Check its version and contents.")
    print(json.dumps(compute(), indent=2))


if __name__ == "__main__":
    main()
