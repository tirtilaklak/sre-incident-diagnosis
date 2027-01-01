# What a mitigation pass tells us about diagnosis

**Musa Emin Ozdem** · [ORCID](https://orcid.org/0009-0002-9130-9101) · SRE and incident diagnosis · 27 December 2026

[Read the paper](manuscript/v1.1/paper.pdf) · [NIH contributors to the paper](CREDITS.md)

**[Try a two-minute decision](https://sciencetostartup.com/research/tools/participate/incidents/)** What can an operator report? This voluntary exercise uses a fictional case. Adults may try it once and keep their answer private.

**[What would reviewing only the disputed grades miss?](followup/robustness-check/diagnosis-panel/)** In the source paper’s 100-report comparison, all three models agreed on four of the five reports where the default grade differed from the expert’s. The expert was a co-author. The published numbers do not tell us who was right.

**[How uneven can fault sampling be?](followup/robustness-check/sampling.md)** When the most likely fault can occur 25% more often than the least likely one, the lower bound stays above half. Allow 50% more and it falls below half. This concerns sampling among eleven problems with a passing mitigation.

**[What changes if each fault counts once?](followup/robustness-check/)** Draw one passing mitigation per fault across the eleven remaining faults. The expected share with a failed initial diagnosis lies between 53.95% and 80.22%. As few as three faults could individually exceed half.

An agent reports a cause. Its answer fails the diagnosis check. Later the mitigation passes. Did it correct its diagnosis, use a remedy that works for several causes, or leave service healthy only at the current load?

The public results answer a narrower question. We can bound where those outcomes occurred, even without the original trial records.

**[30 December update](followup/recount.md).** The SREGym team shared the original records. The other eleven problems accounted for 69 of 72 mitigation passes after an explicitly failed initial diagnosis. All eleven contributed. The updated count preserves repeated rows and timeout flags. The historical grader revision remains unconfirmed.

[Working paper v1.1 on Zenodo](https://doi.org/10.5281/zenodo.25703136) · [Research page and PDF](https://sciencetostartup.com/research/sre-incident-diagnosis/) · [Source and checks for v1.1](manuscript/v1.1/) · [Interactive exercise](https://sciencetostartup.com/research/sre-incident-diagnosis/demo/) · [The next twenty customers](https://musaeminozdem.com/writing/the-next-twenty-customers)

Musa Emin Ozdem reviewed the revised paper. It checks all 78 fault pairs and asks whether the original pattern holds in two later submissions. The later submissions show a smaller share of failed initial diagnoses among passing mitigations. These comparisons cannot tell us why. The study has not been peer reviewed. The [first edition](https://doi.org/10.5281/zenodo.25697234) and its [source](manuscript/) remain available.

**[Analysis software v0.3.1](https://github.com/tirtilaklak/sre-incident-diagnosis/releases/tag/v0.3.1)** · [Paper and software history](VERSIONS.md) · [Dataset](https://huggingface.co/datasets/muse26/sregym-mitigation-bounds) · [Reuse terms](REUSE.md) · [Source and build checks](#reproduce-the-findings)

**[New analysis · Could the mix of agents explain the SREGym gap?](followup/decision/README.md)** · [Reproduce offline](followup/decision/check.py)

## What the operator knew before the replay

[Follow-up analysis and checks](followup/README.md) · [Companion essay](https://musaeminozdem.com/writing/the-next-twenty-customers)

OpenAI Codex agents prepared the follow-up for Musa Emin Ozdem. It has not had independent human review. The linked paper records the original contributions.

[Eight studies of agent evaluation](https://sciencetostartup.com/research/agent-evaluation/)

[SWE-CI](https://sciencetostartup.com/research/when-the-pass-count-holds/) · [SREGym](https://sciencetostartup.com/research/sre-incident-diagnosis/) · [RSIBench](https://sciencetostartup.com/research/recursive-self-improvement/) · [Ramsey checkpoints](https://sciencetostartup.com/research/scientific-discovery/) · [WebArena-Pro](https://sciencetostartup.com/research/computer-use/) · [DuplexWorld-Omni](https://sciencetostartup.com/research/multimodal-agents/) · [DivEMT and QE4PE](https://sciencetostartup.com/research/economically-valuable-knowledge-work/) · [MMLU-Pro debate](https://sciencetostartup.com/research/multi-agent-calibration/)

## Two problems change the picture

Of the 13 problems that [SREGym v4, Table 4](https://arxiv.org/pdf/2605.07161v4#page=8) calls new, two hotel problems use the same image-changing operation in [release 1.0](https://github.com/SREGym/SREGym/releases/tag/1.0). Together they account for **39 of the 63 attempts that passed both stages**. These problems were selected after seeing the results.

| New problems | Attempts | Both checks passed | Mitigation passed, diagnosis failed | Share of mitigation passes |
|---|---:|---:|---:|---:|
| Two image faults | 48 | 39 | 0–8 | 0–17.0% |
| Other eleven | 264 | 24 | 64–72 | 72.7–75.0% |
| All thirteen | 312 | 63 | 72 | 53.3% |

The endpoints are attainable under the published totals. They describe missing information in this dataset. There is no sampling confidence level attached. Across all 90 problems there are 370 such outcomes among 1,348 mitigation passes. The same problems repeat across agents and noise conditions.

### How many of the eleven had at least one such pass?

**At least six.** Without added noise, Claude Code alone accounts for 18 mitigation passes after a failed diagnosis. Both image faults already passed both checks on every attempt. With three attempts per problem, the other eleven need at least six problems to account for those 18 passes. [Checking all 2,048 subsets](followup/historical.md) shows that six can also account for the full 64–72 across all configurations. The published totals leave the actual set unknown.

### What keeping the configurations separate adds

If we pool first, nine of the 72 split results can fall on the pair. The smallest difference in shares is 63/87 minus 9/48, or 53.66 percentage points. One configuration rules out the ninth result. The difference becomes 64/88 minus 8/47, or 55.71 points. The gain is 2.04 points using unrounded fractions. Much of the contrast follows from selecting the two highest joint counts. Across [all 78 pairs](bounds/results/pair_sensitivity.csv), the number for which the other eleven must have the higher share rises from eight to fifteen.

### Where the result changes

Compare the same eleven identifiers without added noise. The original four clean configurations imply 43/50 to 45/52 (86.0–86.5%). In [MeldHQ’s later submission](later/shared.csv), three of 18 recorded mitigation passes lacked a passing diagnosis. Nine of 33 attempts lack a mitigation grade. Completing missing outcomes in every consistent way gives 3/25 to 8/23 (12.0–34.8%). Under Radar’s reported 90 × 3 roster and rounding, the [upper bound](later/comparison.json) is 2/22 (9.1%). Radar provides no observed rate for those eleven here. The systems, versions and grading procedures can differ. Pooling would hide the differences, and the records cannot tell us why they arose.

**Check one row.** Without added noise, Codex with GPT-5.4 had 16 mitigation passes on the 13 new problems. Six passed both stages. [Figure 7](https://arxiv.org/pdf/2605.07161v4#page=24) puts three of those six on each image fault, using every attempt on those two. All ten remaining mitigation passes must have occurred elsewhere. [See all eight configurations](bounds/results/image_split.csv).

## Reproduce the findings

Download this repository or clone it and run the following in its root. Python 3.9 or newer is sufficient for the offline checks.

```sh
python3 -B verify.py
```

This validates file fingerprints, recomputes the tables and tests the bounds on small exhaustive examples. It checks corruption, duplicate and missing records, timing and invalid decisions. Two additional source tests need the pinned upstream archives. For the full source check, install Poppler and Pillow, then run the following. It downloads public evidence into temporary storage, compares regenerated outputs and executes no upstream benchmark or trajectory code.

```sh
python3 -B verify.py --sources
python3 -B verify.py --paper 1.1
```

The paper check needs Tectonic and a TeX bundle. It rebuilds [v1.1](manuscript/v1.1/README.md) and compares the extracted text and all fifteen rendered pages with the archived PDF. The original command, `python3 -B verify.py --paper`, still checks the ten-page [v1.0](manuscript/README.md). The [analysis snapshot](https://github.com/tirtilaklak/sre-incident-diagnosis/tree/06e3b0d9ce57fed551535dd7cdca1867de5f24d0) predates the v1.1 manuscript. Use this checkout for the new edition.

| Question | Evidence and code |
|---|---|
| Can another reader recover the counts? | [Rounded percentages, conditional rates and floors](recount/README.md) |
| Why can at most eight outcomes land on the pair? | [Proof, endpoint constructions and all 78 alternative pairs](bounds/README.md) |
| Do two figure readers agree? | [Rendered-page check](replication/README.md) and [native image reader](bounds/extract.py) |
| What did each grader inspect? | [Historical and later code maps for 90 problems and the 17-problem Lite suite](oracles/README.md) |
| Did an agent change the workload before submitting a diagnosis? | [Five cases from a separate 255-attempt submission](later/README.md) |
| Which new observations would resolve the ambiguity? | [Optional companion fixture](benchmark/README.md) and [upstream proposal](benchmark/UPSTREAM.md) |
| When should an engineer buy another check? | [Download and open the interactive exercise](demo/index.html) and [check its costs](decision/README.md) |
| Which claims would require a new study? | [Forecast protocol for review](decision/forecast-preregistration.md), [earlier design](decision/protocol.md) and [nearby work](docs/related-work.md) |

## Why the timing matters

A [later public submission](https://github.com/SREGym/SREGym/issues/1298) contains 255 trajectories on 85 problems. Five pass mitigation after a failed diagnosis. In two of the five, the tool calls show attempted workload changes before the first explicit submission request. Both are repetitions of one retry-storm problem. All five mitigation submissions have empty solution fields. The submission tells us little about the agent’s final explanation. It cannot fill in the original paper’s records.

## Replication invitation

If you operate a test cluster, try to break the equality in the [checkout example](decision/README.md). File an issue naming one observable field that differs between the two causes **before** the paid replay. Include the time the field becomes available and how it changes your Go or Hold decision. Synthetic or redacted evidence only. Do not attach production logs or credentials.

## Status and attribution

This is an exploratory, AI-assisted secondary analysis. OpenAI Codex and parallel AI agents extracted the public inputs, developed the bounds, examined code and trajectories, generated software and drafted explanations. Page 12 of v1.1 describes the use of AI. Both extraction methods use the same published figures. There has been no independent human replication or new agent evaluation. These results do not establish deployment safety or imply upstream acceptance.

The original SREGym results belong to [Clark and colleagues](https://arxiv.org/abs/2605.07161v4). The later submission is credited separately above. This repository includes derived tables, source references, teaching examples and software. It omits the source PDFs, live incident logs, raw trajectories and credentials. Cite the [working paper](https://doi.org/10.5281/zenodo.25703136) using [BibTeX](manuscript/v1.1/citation.bib) or [CITATION.cff](CITATION.cff). If you use the software, record the commit and credit the underlying sources.

## Source check · 30 December 2026

The eight public rows imply 135 mitigation passes on the 13 new faults. Of these, 63 also passed diagnosis, leaving 72 mitigation passes without a recorded diagnosis pass.

[Original source](https://arxiv.org/pdf/2605.07161v4#page=8) · [Check the calculation](https://sciencetostartup.com/research/tools/evidence/#sre-incident-diagnosis) · [Study plan](https://sciencetostartup.com/research/tools/participate/protocol/)
