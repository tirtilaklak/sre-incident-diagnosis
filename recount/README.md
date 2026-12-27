# When mitigation passes and the initial diagnosis fails

The SREGym paper gives diagnosis, mitigation and joint pass rates. Those three rates let us ask how many successful mitigations lacked a passing initial diagnosis. Across eight configurations, **370 of 1,348 mitigation passes** fall in that category under the reconstruction below. The denominator counts attempts. The same 90 problems appear repeatedly.

[All configurations and groups](results/sregym.csv) · [Pooled counts](results/strata.csv) · [Conditional checks](results/table5.csv) · [Retry means](results/table12.csv) · [SWEOps](results/sweops.csv) · [Leaderboard](results/leaderboard.csv) · [Leaderboard summary](results/leaderboard_summary.csv)

## Reproduce offline

Run these commands from this directory with Python 3.9 or newer. The first command checks the committed files byte for byte. The last rewrites the seven CSVs.

```sh
python3 -B recount.py --check
python3 -B -m unittest discover -s .
python3 -B recount.py
```

The only input is [published.json](inputs/published.json). It contains the source URLs, UTC retrieval times and SHA-256 digests of the public responses. The script rejects changes to this snapshot. The tests cover missing, truncated, modified, inconsistent and ambiguous inputs.

To check against fresh public sources, run `python3 -B capture.py > fresh.json` with curl and Poppler's pdftotext installed. Inspect the differences before using any new data. The script reads public pages and prints JSON. It never runs benchmark agents. PDF extraction depends on the version of Poppler. The two SWEOps rows are manual transcriptions embedded in the script, so inspect the rendered figure separately. Live leaderboard contents and page markup can change.

## How the SREGym counts were recovered

[SREGym v4](https://arxiv.org/pdf/2605.07161v4#page=7) specifies three runs per problem. Table 3 on page 7 covers 90 problems. Table 4 on page 8 splits them into 34 Ported, 43 Similar and 13 New problems. We assume equal trial weights, no missing outcomes and ordinary rounding to the nearest tenth of a percentage point. The two Stratus blocks in Tables 4 and 5 omit model names. We align them by Table 3 order and check the summed groups independently.

1. Read D as a passing initial diagnosis, M as a passing mitigation and J as both on the same run. For a displayed percentage p and denominator n, enumerate integers k from 0 through n satisfying `p − 0.05 ≤ 100k/n < p + 0.05`. The implementation uses integer comparisons. No half-ties occur here.
2. Keep only triples satisfying `max(0, D + M − n) ≤ J ≤ min(D, M)`. Each of the 32 rows has one compatible triple. The minimum and maximum columns report that search for each count. The script refuses to pick among multiple feasible solutions.
3. The four disjoint counts are J, D − J, M − J and n − D − M + J. All 24 subgroup sums for D, M and J reproduce Table 3. Never add the All rows to their components.
4. Divide M − J by M for the share of mitigation passes, or by n for the share of attempts. Fields ending in `from_rates_pct` instead use the printed percentages directly. Calculated percentages use four decimals for reproducibility. That formatting implies no extra measurement precision.

| Group | Attempts | Mitigation passes | Mitigation only | Share of passes |
|---|---:|---:|---:|---:|
| Ported | 816 | 536 | 143 | 26.7% |
| Similar | 1,032 | 677 | 155 | 22.9% |
| New | 312 | 135 | 72 | 53.3% |
| All | 2,160 | 1,348 | 370 | 27.4% |

### Which outcomes are forced by the margins?

Even with maximal overlap, at least `max(0, M − D)` mitigations lack a passing diagnosis. At most `min(M, n − D)` do. Divide both limits by M for the percentage bounds. For Stratus with Sonnet 4.6 without injected noise, the floor is 46/212 (21.7%) and the reconstructed share is 64/212 (30.2%).

Pooling all attempts first gives a floor of 117. Respecting the eight configurations gives 134. Respecting each configuration and problem group gives 152. The last two columns with counts above a floor depend on which margins are fixed. No floor estimates the number of lucky fixes.

If a group contains g mitigation-only outcomes and p problems, between `ceil(g/3)` and `min(g,p)` problems can account for them in one configuration. Across configurations we use the largest lower bound within each group and cap its total count at p, then sum across disjoint groups. This gives 24–90 distinct problems using Tables 3–4 alone. Per-problem evidence could narrow the range.

### What the conditional rates and retries tell us

[Table 5](https://arxiv.org/pdf/2605.07161v4#page=9) divides J by D and M − J by n − D. Fifteen of 16 checks agree after rounding. For Claude Code without injected noise, 164/196 rounds to 0.837. The paper prints **0.836**. The reason is unknown. Both numbers remain in the output.

[Table 12](https://arxiv.org/pdf/2605.07161v4#page=21) gives Stratus means grouped by the initial diagnosis result. The differences subtract the mean with D from the mean without D. The table includes failed mitigations. Neither retry counts nor reads reveal which agents revised a diagnosis. No trial-level records were reconstructed.

## Two separate comparisons

[SWEOps-Bench v1, Figure 7b](https://arxiv.org/pdf/2611.06099v1#page=14) reports four integer cells per configuration. Verified recovery without joint fault localization occurred in 8 of 17 recoveries for Codex and 12 of 29 for Claude Code. Each evaluated 55 tasks. [Page 9](https://arxiv.org/pdf/2611.06099v1#page=9) defines Overall Recovery. Figure 7a uses system-side recovery. We cannot determine which report revision Figure 7b grades. These counts stay separate from SREGym.

The [SREGym leaderboard](https://www.sregym.com/leaderboard) snapshot was taken on 27 December 2026 at 17:26:56 UTC. The public page embeds both tables. Source position records array order, independent of displayed rank. The star marks third-party submissions, which the site says the SREGym team verified. An absent star conveys no independent verification status.

- [Lite-1004](https://www.sregym.com/problems/cohorts/sregym-lite) lists 17 faults and 31 entries. Fourteen entries display matching M and J rates. Ten display 100% for all three measures.
- [SREGym-1120](https://www.sregym.com/problems/cohorts/sregym-1120) lists 85 faults. The 11 entries without noise and five with noise are separate views. Eight entries match the paper's configuration labels and displayed rates. The source does not establish that each entry was rerun on the current cohort.

Leaderboard calculations use displayed rates only. Equal rounded numbers can hide a small difference. We infer no trial counts and draw no time trend or production reliability estimate.
