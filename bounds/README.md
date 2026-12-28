# Where the mitigation passes can be

SREGym reports joint passes by problem. It reports successful mitigations and diagnoses for whole groups. There is enough information to place some of the difference, even without the original run logs.

## The two hotel faults

On [the authors’ 90-problem list](https://www.sregym.com/problems/cohorts/sregym-0508), 13 faults are in New Failures. Exactly two of those 13 use the image check in [release 1.0](https://github.com/SREGym/SREGym/releases/tag/1.0). We selected these two after inspecting the figures. They are the only IDs in this group ending in `_correlated`. Other problems also model correlated failures.

| Configurations in figures 7 and 8 | Claude Code | Stratus with Sonnet | Codex | Stratus with Kimi |
|---|---:|---:|---:|---:|
| Faulty image, clean | 3 | 3 | 3 | 3 |
| Incompatible update, clean | 3 | 2 | 3 | 1 |
| Faulty image, noisy | 2 | 2 | 2 | 3 |
| Incompatible update, noisy | 3 | 1 | 3 | 2 |

Each cell counts passes on both diagnosis and mitigation out of three attempts. The two rows sum to 21 and 18 across both noise conditions. Across all 13 problems there are 63 joint passes in 312 attempts. [Cell values](joint.csv) · [Source figures](https://arxiv.org/pdf/2605.07161v4#page=24)

## Why one more bound is possible

Take a single configuration in a single group. Let J be the count passing both stages, M the count passing mitigation, and R = M − J. A fault with j joint passes has 3 − j slots left. Sum those slots inside a subset to obtain A and outside it to obtain B.

If x of the R mitigation-only outcomes land inside the subset, x cannot exceed A or R. At most B can land elsewhere. Thus

    max(0, R − B) ≤ x ≤ min(R, A).

These bounds are sharp under the stated marginals. Fill slots outside first to realize the lower edge. Reverse the order to realize the upper edge. After assigning R, the unfilled slots always fit the D − J diagnosis-only outcomes because D + M − J ≤ n. Mark the rest as neither. Every intermediate integer is attainable by moving one mitigation-only outcome at a time. Add endpoints across disjoint configuration strata. No independence assumption is needed. The release includes [two constructed examples](results/feasible_examples_not_trials.csv). They prove feasibility. They contain no trial observations.

The share among passing mitigations is x / (J in subset + x), monotone in x. A zero denominator gives no fraction. In the clean Stratus with Kimi row the other 11 can have zero or one mitigation pass. The share is undefined or 100%. The pooled denominator stays positive throughout.

### A check by hand

Clean Codex has 16 mitigation passes and six joint passes on New. Both image rows are 3/3. Those six runs fill the pair. All ten other mitigation passes must therefore occur on the remaining 11 problems. Their individual locations are unknown.

Over all configurations the pair has 48 slots and 39 joint passes. Nine slots remain. Clean Stratus with Kimi has two of those slots, yet the entire New group has only one mitigation-only pass there. That constraint cuts the upper limit to eight. This leaves 64 to 72 on the other faults. The share lies between 64/(24+64) and 72/(24+72). The numerator and denominator move together.

## What changes with the grouping

[All 78 pairs](results/all_pairs.csv) are enumerated. The leading pair contributes 39 joint passes, the next 27. The eleven-fault columns describe each complement. A selected extreme has no valid unadjusted significance test. [Leave-one-system-out checks](results/sensitivity.csv) drop both noise rows of one agent and model combination. The same two faults lead each time. These comparisons reuse measurements.

The [by-check file](results/by_check.csv) gives separate attainable ranges for each configuration, problem group and exact check list. A class can change behavior without changing its name. The v1 assignment is historical context. The current assignment is a sensitivity mapping onto the old figures, including the surviving code for retired problems. Neither is a new execution. Do not add upper bounds over classes in a single stratum.

[Zero joint](results/zero_joint.csv) repeats the calculation for two questions. Across the eight configurations, between 68 and 363 of 370 mitigation-only outcomes must or could fall in a problem and configuration with zero joint passes in its three attempts. On problems with zero joint passes across all 24 attempts the range is 0 to 221. The much wider ambiguity at the problem level is a reason to preserve attempt data.

## What the configuration totals add

The same 13 problems give 78 possible pairs. We chose the two hotel faults after seeing their scores. Their unusually high joint count already forces a large separation. To see how much the method adds, compute the smallest feasible difference between the other eleven and each pair. Each share uses passing mitigations as its denominator. A split is a passing mitigation with a failed initial diagnosis.

| Evidence retained for the selected pair | Pair at the minimum gap | Other eleven at that allocation | Minimum gap | Pairs with positive minimum |
|---|---:|---:|---:|---:|
| Pooled counts and joint totals | 9/48 | 63/87 | 53.66 points | 8 of 78 |
| Also retain all eight configuration margins | 8/47 | 64/88 | 55.71 points | 15 of 78 |

The improvement is **2.04 percentage points**. Subtract the exact gaps 288/517 and 249/464 before rounding. This gain comes from one fewer available slot. In clean Stratus Kimi only one mitigation-only outcome can occupy the pair's two available slots.

[The comparison table](results/pair_sensitivity.csv) retains both exact fractions and percentage points. [The script](pair_sensitivity.py) enumerates nonnegative two-by-two grade counts inside and outside each pair. Within each configuration the unfilled positions on each fault can take any of the three remaining labels. Adding feasible sets across configurations preserves every attainable allocation. One pair with zero joint passes can have no passing mitigations. Its share in that allocation is undefined. The table flags this case and minimizes over defined shares. No undefined allocation occurs in the 15 strictly positive comparisons. These 78 overlapping comparisons reuse the same observations and provide no independent confirmation.

## Reproduction

From the repository root, run the following with Python 3.9 or later. The first three commands work offline. The extraction uses Poppler and Pillow. It reads the native four-color image, cross-checks nine interior points per cell, parses the row labels on both pages, and fails if either mapping or the source fingerprint is wrong.

```sh
python3 -B bounds/analyze.py
python3 -B bounds/check_split.py
python3 -B bounds/pair_sensitivity.py
curl -fsSL https://arxiv.org/pdf/2605.07161v4 -o /tmp/sregym-v4.pdf
python3 -B bounds/extract.py /tmp/sregym-v4.pdf > /tmp/sregym-joint.csv
cmp /tmp/sregym-joint.csv bounds/joint.csv
python3 -B replication/verify.py /tmp/sregym-v4.pdf --check
```

The second extraction uses separately rendered pages, word coordinates and an alternative enumeration. Both read the same published evidence. [Details](../replication/README.md)
