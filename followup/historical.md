# How many faults could account for the diagnosis gap?

**[30 December update](recount.md).** The SREGym team shared the original records. The other eleven problems accounted for 69 of 72 mitigation passes after an explicitly failed initial diagnosis. All eleven contributed. The updated count preserves repeated rows and timeout flags. The historical grader revision remains unconfirmed.

Across the 13 new SREGym problems, 72 attempts passed mitigation after a failed initial diagnosis. The [published counts](../bounds/README.md) put 64 to 72 of those attempts on the eleven problems outside the two hotel image faults.

**At least six of the eleven had such a pass.** In the clean Claude Code configuration, 29 attempts passed mitigation and 11 passed both checks. All six attempts on the two image faults passed both. The other problems must therefore account for the entire difference of 18. With three attempts per problem, five could account for at most 15.

Six problems could also account for all 64 to 72 passes across the eight configurations. The figures leave several sets of six possible. Even if we knew the total was 72, the public evidence would still allow 25 different sets of six. More than six problems may have contributed.

| Total on the eleven | Most on any three | Most on any five | Sets of six that could account for the total |
|---:|---:|---:|---:|
| 64 | 47 | 61 | 28 |
| 68 | 51 | 65 | 28 |
| 72 | 53 | 68 | 25 |

[All nine possible totals](concentration.csv) · [Calculation](historical.py) · [Tests](test_historical.py)

## Reproduce the bounds

Run from the repository root with Python 3.9 or later. Both commands work offline.

```sh
python3 -B followup/historical.py
python3 -B -O -m unittest discover -s followup -v
```

The script recovers integer counts from the [Table 4 percentages](../recount/inputs/published.json) using 39 attempts per configuration. It checks the joint counts against [Figures 7 and 8](../bounds/joint.csv). These files come from [SREGym v4](https://arxiv.org/pdf/2605.07161v4#page=8). The [source check](../verification/README.md) describes how to repeat the extraction.

For each of the 2,048 subsets of the eleven, hold the same problem IDs fixed across configurations. Each joint pass uses one of three slots on its problem. Within a configuration let `R` count mitigation passes after failed diagnoses. Let `P`, `S` and `T` count unused slots on the image pair, the chosen subset and the rest of the eleven.

* The eleven can take any integer `k` between `max(0, R − P)` and `min(R, S + T)`.
* At that value of `k`, fill the chosen subset first. This attains the maximum of `min(k, S)`. The unfilled slots fit the diagnosis-only and neither counts because the four outcomes sum to 39.
* Add configurations one at a time. For each running total on the eleven, retain the largest attainable count on the same subset. Earlier allocations cannot change the slots available in later configurations.

Each `max_on` column maximizes over subsets of one size. Different columns may use different subsets. These are exact possibilities under the published margins, with no assumption that attempts are independent. The image pair was chosen after inspecting the scores. This analysis uses no original trial records.

## Check a historical export

**Analysis plan before inspecting any export, 30 December 2026.** Use the initial diagnosis grade and the mitigation grade on the same attempt. Keep the [13 problems](cohort.csv) fixed. Expect three attempts per problem for each of eight agent and noise combinations. The 312 attempts should include 63 passes on both checks, 27 on diagnosis alone, 72 on mitigation alone and 150 on neither. Of the 72, expect **64–72 on the eleven**. This is a historical reconciliation. A fresh fault family would be needed to test generalization.

Confirm the original grader revision from the source documentation before running the check. The [release 1.0 map](../oracles/v1.csv) identifies the pair but cannot establish which grader actually ran. If the revision is unknown or differs across rows, resolve it first. The script checks the supplied label for consistency and cannot authenticate the grader.

Keep the export outside the repository. Supply a UTF-8 CSV with only this header and the four nonnegative integer counts per problem and configuration. Omit names and run identifiers.

```csv
problem_id,configuration,grader_revision,n,both,diagnosis_only,mitigation_only,neither
```

Use the configuration names in [the figure table](../bounds/joint.csv). The prefixes `claude`, `codex`, `stratus_s` and `stratus_k` identify Claude Code, Codex, Stratus with Sonnet and Stratus with Kimi. Append `_clean` or `_noisy`. Set `n` to 3. Use one documented revision identifier of up to 128 characters made of ASCII letters, digits, periods, underscores or hyphens, beginning with a letter or digit. Supply that identifier independently as `GRADER_REVISION`.

```sh
python3 -B followup/historical.py --counts /path/outside/repo/counts.csv --grader-revision "$GRADER_REVISION"
```

The default check requires all 104 distinct cells. It compares every joint count with the figures and each configuration’s four totals with Table 4. With full coverage it also reports how many of the eleven faults had at least one mitigation-only pass. Stop on any disagreement, even if the pooled count lands in range. Reconcile the grader and the attempt denominators before interpreting the result. Do not replace missing grades with failures.

For an incomplete export, add `--partial`. The script subtracts the supplied counts and bounds the remaining outcomes using only unreported cells. The result remains conditional on the published margins. **Seven cells suffice to resolve the pooled count** because the other nine image cells already have three joint passes each.

| Image problem | Configurations with room for a mitigation-only pass |
|---|---|
| `faulty_image_correlated` | `claude_noisy`, `codex_noisy`, `stratus_s_noisy` |
| `update_incompatible_correlated` | `stratus_s_clean`, `stratus_s_noisy`, `stratus_k_clean`, `stratus_k_noisy` |

Subtract the seven mitigation-only counts from 72. That determines the total on the eleven while leaving its distribution unresolved. Only the full export can check all 104 cells. Neither result would show whether the agent learned the cause before acting or whether the remedy held under renewed load.
