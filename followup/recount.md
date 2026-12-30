# Where 69 of the 72 mitigation passes occurred

**Musa Emin Ozdem · 30 December 2026 · Research update to [working paper 1.1](https://doi.org/10.5281/zenodo.25703136)**

Two hotel image faults accounted for 39 of the 63 rows that passed both diagnosis and mitigation. They accounted for just **three of the 72** where the initial diagnosis failed and mitigation passed. The other **69** were spread across all eleven remaining problems.

The [published tables and figures](https://arxiv.org/pdf/2605.07161v4#page=8) placed the count for those eleven between 64 and 72. The SREGym team shared the underlying results and gave permission to report the aggregate split. The workbook and individual records remain private. The source team has not verified this interpretation.

## Two questions with different denominators

* Where did the 72 cases occur? The eleven problems account for 69/72, or **95.8%**.
* On those eleven problems, how often did a passing mitigation follow a failed diagnosis? Of 93 passing mitigations, **69/93 (74.2%)** followed a failed initial diagnosis. The corresponding share for the two image faults was **3/42 (7.1%)**.

| Problems | Passed both | Mitigation passed after failed diagnosis | All mitigation passes |
|---|---:|---:|---:|
| Two hotel image faults | 39 | 3 | 42 |
| Other eleven | 24 | 69 | 93 |
| All thirteen | 63 | 72 | 135 |

These are observations from the original runs. The two image problems were selected after inspecting the results. The contrast describes this sample. It does not identify the cause of the difference.

## Counting and checks

The plan called for identifying the original grader revision before counting. We went ahead with a descriptive count of the recorded grades without that revision. We cannot verify how the grader produced them.

We retained 312 rows, three for each of 13 problems under eight combinations of agent and noise. All 72 had an explicit negative diagnosis grade and a positive mitigation grade on the same row. A blank grade could not qualify. All 104 counts of joint passes matched the public figures. The 24 published percentages for the new problems in Table 4 also matched.

Four pairs of rows have identical values across all 18 fields. Six of the 72 have a timeout flag. Row identity and the exact historical grader revision remain unresolved. Counting identical rows once within each configuration and excluding timeout flags leaves **60 of 63** on the other eleven. Every one of those problems still contributes. This sensitivity check changes the denominator. It does not replace the original count or establish that repeated rows were duplicate attempts.

An initial grade tells us what the agent reported at that stage. It cannot establish what the agent learned before acting or whether the service stayed healthy when traffic returned.

## What can be reproduced publicly?

The [original analysis plan and bounds](https://github.com/tirtilaklak/sre-incident-diagnosis/blob/a37789287c75b7fca629c28b27b78183b3802890/followup/historical.md) were committed before we inspected the workbook. The public counts alone allow several answers. The new script takes 69 as a reported input, checks that the public bounds admit it and computes the fractions. It cannot derive the private count, the row checks or the number of contributing problems from those bounds.

~~~sh
python3 -B followup/historical.py
python3 -B followup/recount_split.py
python3 -BO -m unittest discover -s followup
~~~

OpenAI Codex performed the tabulation and a second read of the source for Musa Emin Ozdem. Agreement between two AI calculations supplies a cross-check. Independent human review and a prospective test on new faults remain open.
