# Could the mix of agents explain the SREGym gap?

An operator sees a passing mitigation check. How often did the initial diagnosis also pass? The answer differs sharply between two hotel image faults and the other eleven new problems. A pooled comparison could be misleading if a particularly successful agent handled most of one group.

The published counts let us check each agent and noise setting separately. **In seven of eight settings the gap is at least 25 percentage points.** In the eighth it is either 100 points or undefined. No feasible allocation reverses the direction.

For each group, count the mitigation passes without a diagnosis pass and divide by all mitigation passes. Subtract the share on the two image faults from the share on the other eleven. The table gives every setting the [source paper](https://arxiv.org/pdf/2605.07161v4#page=8) reports for those 13 problems.

| Agent | Clean gap, points | Noisy gap, points |
|---|---:|---:|
| Claude Code · Sonnet 4.6 | 78.3 | 25.0 to 44.0 |
| Codex · GPT-5.4 | 100 | 43.3 to 66.7 |
| Stratus · Kimi K2.5 | 100 or undefined | 83.3 to 100 |
| Stratus · Sonnet 4.6 | 71.6 to 88.9 | 33.3 to 88.9 |

In the clean Kimi setting the thirteen problems together have one more mitigation pass than joint pass. All four joint passes came from the image faults. If the extra pass was also on an image fault, there were no mitigation passes on the other eleven. Dividing by zero would be meaningless. Otherwise the share on the other eleven is one out of one and the image share is zero.

## Giving each setting the same weight

Use only the seven settings where both denominators must be positive. Keep that set fixed. The [public tables and figures](../../bounds/joint.csv) allow 128 vectors of counts across the eight settings. The mean of the seven gaps ranges from **62.12 to 80.96 points**. Giving every mitigation pass the same weight would answer a different question.

The [reported aggregate](../recount.md) puts three of the 72 mitigation passes after failed diagnosis on the two image faults. Taking three as an additional constraint leaves 26 vectors, and the mean gap ranges from **71.14 to 76.10 points**. The public calculation cannot verify that input. All 128 possibilities already imply the direction above.

These are feasible ranges, not sampling intervals. The two faults were chosen after inspecting joint passes. Configurations share tasks and the original grader revision remains unknown. This comparison rules out a reversal from pooling these settings. It cannot tell an operator that a service recovered, or that a new fault will behave the same way.

## Verify the limits

Run `python3 -B followup/decision/check.py` at the repository root with Python 3.11. The check uses the pinned [Table 4 transcription](../../recount/inputs/published.json) and [Figures 7 and 8](https://arxiv.org/pdf/2605.07161v4#page=24). It needs no workbook.

After assigning the joint passes, fill the remaining slots on the image pair with mitigation-only, diagnosis-only and neither outcomes. The remaining counts go to the other eleven. The code verifies the feasible counts by direct enumeration and by slot capacity, then checks every combination across settings. The [endpoint examples](bounds.json) are constructions, not observations. Tests also check a fabricated reversal, a missing denominator and an impossible pooled count.

OpenAI Codex prepared and checked this analysis for Musa Emin Ozdem.
