# A second reading of the SREGym heatmaps

Two of the 13 problems in the New group account for **39 of 63 joint passes** across eight configurations. The published evidence leaves room for **zero to eight** of the group's 72 mitigation-only outcomes on those two problems. The other 11 must account for **64 to 72** mitigation-only outcomes and exactly 24 joint passes.

The pair consists of `faulty_image_correlated` and `update_incompatible_correlated`. These IDs end in `_correlated`. The [project catalog](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/Problem%20List.md#L4-L6) also classifies `kubelet_crash` as a correlated failure. The pair was selected after the results were available. This comparison cannot establish that a failure type or grader caused the difference.

## Reproduce from the original figures

[Appendix H and Figures 7–8](https://arxiv.org/pdf/2605.07161v4#page=23) define a cell as the number of runs out of three that passed both diagnosis and mitigation. The script reads the PDF independently of the other analyses. It requires Python 3.9+, Pillow, and Poppler's pdftoppm and pdftotext. The checked runs used Pillow 11.3.0 and Poppler 26.10.0.

From this directory, obtain the versioned PDF or supply an existing copy at the same path.

```sh
curl -fLsS https://arxiv.org/pdf/2605.07161v4 -o sregym.pdf
python3 -B verify.py sregym.pdf --check
python3 -B verify.py sregym.pdf --dpi 240 --check
```

Omit `--check` to regenerate [the configuration bounds](independent.csv) and [the 13 rows in each condition](new_faults.csv). The script verifies the PDF and cohort digests before reading cells. No benchmark runs are required.

The [SREGym-0508 cohort](https://www.sregym.com/problems/cohorts/sregym-0508) supplies the 90 IDs and their groups. [cohort.csv](cohort.csv) records the visible headings and linked IDs retrieved on 27 December 2026 at 17:31:41 UTC. The page response had SHA-256 `d718f78763c1e6aba5e054c5db2f964b5b470ee19e49ccafb61f43f4cb639412`. A fresh response can differ even if the extracted list is unchanged. To compare the current list use `python3 -B cohort.py | diff - cohort.csv`.

## Independent checks

1. Render pages 24 and 25 as RGB rasters at 300 dpi. Use word positions from the text layer to align the 90 row labels, the four agent columns and the four color scale ticks. Normalize spaces, hyphens and underscores when matching IDs. Reject missing or duplicate rows.
2. Read a 7 × 7 pixel patch at each cell center. Reject patches with mixed colors or an ambiguous match to the color scale. Compare all 720 cells with [the first reader](../bounds/joint.csv) by problem ID, configuration and noise condition. A swap within a group can preserve the totals. Any unequal cells now fail the check and the error lists each conflicting ID. Repeating the extraction at 240 dpi gave the same 32 joint totals and both output files.
3. Read Tables 3 and 4 separately from the raw text stream. Match each rate to the nearest whole count and verify the rounding error is less than half a displayed unit. All eight overall joint totals and the 24 group totals match the figures. The two Stratus rows follow the model order in Table 3.
4. For each problem, subtract the joint count from three. Enumerate every way to fill the remaining positions with mitigation only, diagnosis only or neither. Combine the possibilities across problems within each subset and keep only combinations that reproduce all three New-group margins. This establishes feasible ranges without inventing trial labels.

## Why eight is the upper bound

The two problems have 48 attempts, leaving nine positions after 39 joint passes. In the clean Stratus-K configuration, the pair has two available positions but the whole New group has just one mitigation-only outcome. This removes one position from the pooled upper bound. Every integer between zero and eight is feasible under the stated margins.

| Configuration | Noise | Pair joint | Pair mitigation only | Other joint | Other mitigation only |
|---|---|---:|---:|---:|---:|
| Claude Code | No | 6 | 0 | 5 | 18 |
| Stratus Sonnet | No | 5 | 0–1 | 2 | 15–16 |
| Codex | No | 6 | 0 | 0 | 10 |
| Stratus Kimi | No | 4 | 0–1 | 0 | 0–1 |
| Claude Code | Yes | 5 | 0–1 | 14 | 10–11 |
| Stratus Sonnet | Yes | 3 | 0–3 | 1 | 5–8 |
| Codex | Yes | 5 | 0–1 | 2 | 3–4 |
| Stratus Kimi | Yes | 5 | 0–1 | 0 | 3–4 |

Each row's two mitigation-only counts sum to a fixed total. One subset's minimum goes with the other's maximum. Pooled across configurations, the share of mitigation passes without a passing initial diagnosis lies between 0% and 17.0% for the pair and between 72.7% and 75.0% for the remaining 11. In the clean Stratus Kimi row, the remaining 11 can have zero mitigation passes. Their share is undefined in that allocation.

These bounds describe repeated attempts on the published problems. The figures do not tell us when a diagnosis changed, what an agent learned from a repair or whether recovery persisted.
