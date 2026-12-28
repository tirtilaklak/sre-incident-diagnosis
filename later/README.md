# What preceded the five split verdicts?

[Submission #1298](https://github.com/SREGym/SREGym/issues/1298) reports a later, clean 85-problem run of MeldHQ MCP with Claude Code. A [maintainer confirmed its addition to the leaderboard](https://github.com/SREGym/SREGym/issues/1298#issuecomment-8088186124). The agent and cohort differ from the paper. The submission does not establish the precise benchmark checkout.

| Diagnosis | Mitigation passed | Failed | Missing |
|---|---:|---:|---:|
| Passed | 228 | 7 | 5 |
| Failed | 5 | 0 | 7 |
| Missing | 0 | 0 | 3 |

Of 255 attempts, 240 have both verdicts. All 252 recorded diagnoses match a submission request, the CSV text after shell tokenization and a linked diagnosis receipt.

**Two of the five** diagnosis-failed, mitigation-passed traces show workload changes attempted before even the first submission request. Both concern the same retry-storm problem. Including temporary probe pods raises the count to four. The tool arguments document attempts. They cannot tell us when an agent understood the cause or whether a command restored service.

All five have a mitigation receipt and an empty mitigation solution. Two sent both stages in a single tool step. Three have a recovery-tool response after the last observed workload write. No independent cluster-state snapshot accompanies the submission. These records alone cannot adjudicate whether a second diagnosis would be accurate, whether the initial grade was correct or whether recovery lasted.

See [rules and clarifications](method.md), [case-level step indices](cases.csv) and [summary](summary.json). Run `python3 review.py` in this directory to rebuild from the pinned public attachment. Only aggregate metadata and step indices are written. Run `python3 -m unittest -v` for offline checks. The script uses only the standard library, reads untrusted data in memory and never executes a downloaded command. This descriptive audit and its code are AI-assisted.

## What changes on the same eleven IDs?

Start with the original New group and remove the two hotel faults selected after seeing the results. The remaining eleven IDs occur in the later MeldHQ submission. Only 70 of the original 90 IDs occur in that submission, and one hotel fault, `faulty_image_correlated`, is absent. A shared name alone does not establish that two implementations or graders agree.

| Evidence | Passing mitigations with failed initial diagnosis | Interpretation |
|---|---:|---|
| [Original four clean configurations](../bounds/results/sensitivity.csv), 132 attempts | 43/50 to 45/52 (86.0–86.5%) | Feasible limits under the published margins |
| [MeldHQ + Claude Code, Sonnet 5.5](https://github.com/SREGym/SREGym/issues/1298), 33 attempts | 3/18 (16.7%) | Recorded mitigation passes only |
| Same MeldHQ attempts | 3/25 to 8/23 (12.0–34.8%) | Sensitivity to completing every missing grade |
| [Radar + Claude Code, Opus 5.5](https://radarhq.io/blog/sregym-leaderboard), assumed 33 attempts | At most 2/22 (9.1%) | Conditional bound from overall rates |

Of the 33 [MeldHQ rows](shared.csv), 15 passed both grades, three passed mitigation alone and six passed diagnosis alone. Nine lack a mitigation result. Four of those passed diagnosis, two failed it and three lack both flags. For the lower limit, assign passing mitigation and passing diagnosis to all seven compatible attempts and fail the other two mitigations. For the upper limit, assign passing mitigation and failed diagnosis to all five compatible attempts and fail the other four mitigations. The range describes possible completions. No missing grade is an observed failure.

Radar reports 90 faults with three attempts each on SREGym-0508. The [pinned leaderboard entry](https://github.com/SREGym/SREGym-website/blob/3e1bc26527af5c67a0fc23f74931336043c55b05/lib/leaderboard-data.ts#L63-L81) retains these results on a display that also includes other cohorts. If the stated roster, three attempts per ID and ordinary nearest-tenth rounding apply, the overall percentages uniquely imply 267 diagnosis passes, 259 mitigation passes and 257 joint passes out of 270. Only two splits and eleven mitigation failures exist anywhere. Even if all are within these eleven IDs, at least 22 of 33 mitigations pass. This yields the upper limit. The actual subgroup count remains unknown.

Different systems, cohort definitions, dates and scoring can all matter. The [registry retirement and subsequent grader change](../oracles/README.md) illustrate why the runs should stay separate. No trend or causal explanation follows.

Run `python3 -B later/comparison.py` from the repository root to check [the results](comparison.json). Add `--sources` to rebuild the overlap from the pinned submission and check the leaderboard entry against its source file. The archived commands are treated as data. Add `--write` with `--sources` to regenerate the two outputs.
