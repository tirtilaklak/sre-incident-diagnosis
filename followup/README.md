# When can checkout reopen?

**[30 December update](recount.md).** The SREGym team shared the original records. The other eleven problems accounted for 69 of 72 mitigation passes after an explicitly failed initial diagnosis. All eleven contributed. The updated count preserves repeated rows and timeout flags. The historical grader revision remains unconfirmed.

**Synthetic incident.** A customer sees “payment failed” and tries again. The second attempt returns a receipt. The operator needs to know whether both attempts took payment. A healthy status endpoint cannot answer that question.

Run these commands at the repository root with Python 3.9 or later. The first two show only what reached the operator by the specified second.

```sh
python3 -B followup/study.py --at 14
python3 -B followup/study.py --at 44
python3 -B followup/study.py
python3 -B -m unittest discover -s followup -v
```

## What the operator could know

At ten seconds the operator thinks the first request timed out before the processor took payment. The operator pauses new checkouts five seconds later. [The timeline](timeline.csv) records when each event happened and when the operator could see it, both in seconds since the first attempt. The processor captured order A17 at seconds 0 and 4, but the operator first saw the records at seconds 35 and 36.

| Elapsed time | New evidence or action |
|---|---|
| 30 s | The status endpoint returns HTTP 200. |
| 35–36 s | Capture references C101 and C102 both belong to A17. |
| 40 s | The operator revises the diagnosis to a duplicate capture on retry. |
| 45 s | The operator keeps checkout paused and requests a replay. |
| 50–60 s | The first replay produces 40 captures for 20 orders. |
| 70 s | The operator changes the test client to reuse a payment key across retries. |
| 80–90 s | The first successful replay produces one capture for each of 20 orders. |

Only the second capture notice establishes a duplicate here. It arrives too late to explain the first action and early enough to inform the hold. The later replay says nothing about whether anyone reversed the extra capture on A17.

The simulated processor treats a repeated key as the same payment. Each test order gets one retry. A new key on every attempt creates a second capture. The tests vary the number of orders retried from zero to twenty. **With no retries, both clients pass.** Even one retry exposes the difference. The check counts captures per order because one missing payment could otherwise hide one duplicate.

This exercise extends the [request-count example](../decision/) with a fictional payment ledger. No live processor, agent or operator took part. To test whether a revised diagnosis helps, give independent operators identical pre-replay telemetry and randomly show either account. Compare unsafe reopenings and unnecessary holds against the next controlled replay. If the revision fails to improve decisions, keep the interpretation limited to the benchmark. This example is ineligible for the separate [forecast study](../decision/forecast-preregistration.md).

## How widely the original results were spread

At least six of the eleven other faults had a mitigation pass after a failed diagnosis. The [historical analysis and count checks](historical.md) show why six is the smallest possible number and which seven cells would resolve the pooled count. This calculation uses the published figures and totals. The next comparison needs new observations.

## A fixed comparison for the next submission

In the original [13-problem analysis](../bounds/), two hotel faults accounted for 39 of 63 joint passes. At least 64 of the 72 mitigation passes following a failed initial diagnosis fell on the other eleven. The pair was chosen after seeing those results.

For a future comparison, [the roster](cohort.csv) uses only the [release 1.0 source map](../oracles/v1.csv). Among the 13 new faults, select those that share the [image-changing operation](https://github.com/SREGym/SREGym/blob/8e993d4020eb611d13e1e1f254bb837714792316/sregym/generators/fault/inject_app.py#L357-L372) and the `IncorrectImageMitigationOracle` check. This selects `faulty_image_correlated` and `update_incompatible_correlated`. The script pins the map digest and both identifiers. A [later registry](../oracles/README.md) retired the first ID. Leave it missing if unavailable and report that the comparison could not run.

Use the first new, complete three-attempt submission on this release without injected noise. Publish the protocol and code hash before looking at scores. Record every candidate and exclusion. Pin the agent configuration and diagnosis judge revision before collection. Keep the grader code at commit `8e993d4020eb611d13e1e1f254bb837714792316`. Keep both diagnoses and every remedy with timestamps in the [companion record](../benchmark/). The original diagnosis grade remains the primary measure.

Supply a CSV with this header to `python3 -B followup/study.py --score attempts.csv`.

```csv
configuration,commit,noise,problem_id,attempt,initial_diagnosis,mitigation
```

Use one configuration ID, the full commit above and noise 0. Include attempts 1, 2 and 3 for each ID. Grades are 1 for pass and 0 for fail. The scorer checks the declared metadata and 39 distinct records. Verifying the actual grader and logs requires a separate source audit.

For each group, divide mitigation passes with a failed initial diagnosis by all mitigation passes. Report the eleven’s share minus the pair’s share. A positive difference repeats the direction. A zero or negative difference does not. A group with no mitigation passes leaves the comparison undefined. There is no prospective result or registration yet.

## Rechecking SREGym Table 5

For Claude Code without noise, [Table 3](https://arxiv.org/pdf/2605.07161v4#page=7) shows 72.6% passing diagnosis and 60.7% passing both checks. Across 270 attempts those percentages uniquely imply 196 and 164. The fraction 164/196 rounds to **0.837**. [Table 5](https://arxiv.org/pdf/2605.07161v4#page=9) prints **0.836**.

Dividing the displayed percentages, 60.7/72.6, also gives 0.836 after rounding. That calculation matches just 5 of the 16 published rates. Reconstructing counts first matches 15. [Compare every cell](table5.csv) or inspect the [transcribed inputs](../recount/inputs/published.json). The authors’ calculation remains unknown. The bound on the two faults uses Table 4 and Figures 7–8, so this discrepancy leaves it unchanged.
