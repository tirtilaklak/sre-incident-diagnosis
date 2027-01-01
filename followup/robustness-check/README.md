# If each fault counts once, how often did diagnosis fail?

**Musa Emin Ozdem** · SREGym · 30 December 2026

Suppose a reviewer wants one passing mitigation from each of eleven faults. The [earlier count](../recount.md) gives 69 failed initial diagnoses among 93 passing mitigations. Drawing from that pool gives more weight to faults with more passes.

Draw one passing mitigation at random **within each fault** instead. The expected share with a failed initial diagnosis lies between **53.95% and 80.22%**. Both limits fit the available counts. The expectation stays above half even when every fault counts once.

Can we say a majority of the faults had more passes after failed diagnoses than after successful diagnoses? **No. As few as three of eleven could meet that test.** All eleven could also meet it. The same counts support both answers.

## When the conclusion changes

Across all thirteen faults, **69 of 72** passes after failed diagnoses came from the eleven. Counting identical rows once within each configuration and dropping timeout flags changes that split to **60 of 63**. All eleven still contribute. The published aggregates do not locate the nine exclusions by fault or give a filtered count of all passing mitigations on the eleven. Keep the raw denominator of 93 with the raw numerator of 69.

We tested how many exclusions would cost us the guarantee. Remove only passes after failed diagnoses, keeping at least one per fault. Hold every joint pass in place. Removing a joint pass too could only increase that fault’s share.

| Such passes removed | Left on the eleven | Lowest possible mean |
|---:|---:|---:|
| 0 | 69 | 53.95% |
| 7 | 62 | 50.41% |
| 8 | 61 | 49.65% |
| 9 | 60 | 48.68% |

Eight removals can take the mean below half. The threshold is an exploratory [sensitivity check](sensitivity.csv). We allow any locations consistent with the counts and coverage. We have no evidence that the actual exclusions put the mean below half.

## What if one fault has no such pass?

The [reported count](../recount.md) says all eleven faults had at least one passing mitigation after a failed initial diagnosis. How much does that detail matter? Keep the total of 69 fixed and require at least one passing mitigation of either kind on every fault.

If only ten faults must have a pass after a failed diagnosis, the lowest possible average is **50.0072%**. That clears half by just 1/13,860. If only nine must have one, the floor falls to **47.2403%**. A public count of how many faults contributed would help a reviewer check this conclusion.

This [separate sensitivity check](coverage.csv) changes one coverage assumption at a time. It does not delete any attempts or claim the reported coverage was wrong. [Derivation](method.md#how-much-coverage-does-the-bound-need) · [Run the check](coverage.py) with `python3.11 -IBO followup/robustness-check/coverage.py` from the repository root.

## What if the reviewer samples some faults more often?

Choose a fault, then draw a passing mitigation uniformly within that fault. If the most likely fault is at most 25% more likely than the least likely, the lowest chance of a failed initial diagnosis is **50.69%**. At 50% more likely, the floor drops to **47.91%**. [Check the exact boundary or try your own mix](sampling.md). Two ways of distributing the same 28 tickets yield floors of 47.91% and 58.52%.

## What a reviewer can report

For a question about a randomly chosen pass, report 69/93, or 74.19%. For a review giving each fault one example, report the range. To say what usually happened on **most faults**, the reviewer would need the two pass counts for each fault or a direct count of faults meeting that test.

These calculations pool the eight settings within each fault. They use the [source paper’s public margins](https://arxiv.org/pdf/2605.07161v4#page=8) and two additional [reported facts](../recount.md). The eleven faults contributed 69 such passes, and every one contributed at least one. The source margins alone cannot verify those facts. Without the coverage information, a fault could have no passing mitigation to draw.

The two hotel image faults were set aside after inspecting the scores. No new attempts or human decisions were observed. The ranges describe possible allocations in these records. They say nothing about recovery under renewed load.

## Check the calculation

From the repository root, run `python3.11 -IBO followup/robustness-check/check.py`. The script uses the standard library and public aggregates only. Add `--write` to regenerate the CSV.

[Local plan](plan.md) · [Proof and checks](method.md) · [Code](check.py) · [Working paper](https://doi.org/10.5281/zenodo.25703136)

OpenAI Codex prepared and checked this analysis for Musa Emin Ozdem. The calculations have no independent human replication.

*1 January 2027. GPT-6.2 Sol and GPT-6.1 Terra reviewed selected passages and calculations. These automated checks add no independent human observations.*

## Does a split among graders tell a reviewer where to look?

[A separate panel calculation](diagnosis-panel/) uses the 100 diagnosis reports in Table 2. Checking the 12 split verdicts would find only one of the default grader’s five differences with the expert. These reports cannot be assigned to individual mitigation attempts.
