# What would a review of split votes miss?

Musa Emin Ozdem · ScienceToStartup · 1 January 2027

Suppose an SREGym maintainer keeps the default diagnosis judge and asks two other models for a second opinion. The maintainer can read every report where the models disagree. How many conflicts with an expert would that catch?

**One of five.** Across the 100 diagnoses in [Clark et al., SREGym v4, Table 2](https://arxiv.org/pdf/2605.07161v4#page=6), the three models split on 12. On another four, all three gave the same verdict and the expert gave the opposite one. Reviewing only the splits would miss those four.

The expert was [a co-author on the SREGym team](https://arxiv.org/pdf/2605.07161v4#page=32) working from the same reference as the models. A difference of opinion does not settle who was right. This is a stratified sample of diagnosis reports. We cannot assign any of these disagreements to the 13 new problems or use them to adjust mitigation counts.

## Where the votes went

[Our earlier account](https://github.com/tirtilaklak/sre-incident-diagnosis/blob/4b3785e966dc67f267f9d898df1f7e1b03f5a5f5/docs/related-work.md#L13) reported that Sonnet 4.6, GPT-5.4 and Kimi K2.5 agreed with the expert on 95, 85 and 88 reports respectively. Table 2 also reports how often the models agreed with one another. Together, those six comparisons determine the counts below.

| Models that differed from the expert | Reports | Did a majority match the expert? |
|---|---:|---|
| None | 84 | Yes |
| Sonnet alone | 1 | Yes |
| GPT alone | 3 | Yes |
| GPT and Kimi | 8 | No |
| All three | 4 | No |
| Other patterns | 0 | — |

The default judge is Sonnet. A majority vote would bring one verdict into line with the expert and take eight out of line. It would agree on **88 of 100**, down from 95. The majority would follow Kimi on every report.

For a new audit, keep some capacity for unanimous cases. Record how often a second opinion changes a verdict in each direction. The best division of a review budget would depend on the cost and consequences of the disagreements.

## Why the counts are unique

[Section 2.5](https://arxiv.org/pdf/2605.07161v4#page=6) describes the final diagnosis verdict as binary. We take the six agreement rates to be ordinary unweighted fractions over the same 100 reports, with one complete verdict per judge and report. Under those conditions, each percentage point corresponds to exactly one report, even after rounding to two decimals.

1. Put the reports that differ from the expert into three overlapping sets. The sets have sizes 5 for Sonnet, 15 for GPT and 12 for Kimi.
2. Two models differ exactly where one belongs to that report’s set of dissenters and the other does not. To count the overlap between two sets, add their sizes, subtract their pairwise disagreements and divide by two.
3. GPT and Kimi differ on three reports. Their overlap is (15 + 12 − 3) / 2 = 12. Every Kimi conflict is also a GPT conflict.
4. Sonnet overlaps with Kimi on (5 + 12 − 9) / 2 = 4 reports and with GPT on (5 + 15 − 12) / 2 = 4. Both overlaps must be the same four reports. Subtract them to obtain the remaining counts.

This proof uses only the agreement rates. The calculator also checks whether some assignment of pass and fail counts within those groups can produce all six reported Cohen’s κ values after rounding. It can. We cannot infer individual verdicts, the direction of each difference or which reports should be reopened.

## What if a count moved by one?

As a stress test, let each of the six disagreements vary independently by one report in either direction, including no change. Keep the binary verdicts and 100 reports. Ignore the κ constraints. There are 58 feasible distributions. Between two and five reports still have all three models on one side and the expert on the other. A majority would differ from the expert on five to nine more reports than the default. These are hypothetical changes to the source counts, separate from rounding or sampling uncertainty.

## Check it offline

Run from this directory using Python 3.11 and the standard library.

```sh
python3 -IB diagnosis.py
python3 -IB test_diagnosis.py -v
```

The [expected output](expected.json) includes the six disagreement counts and the eight possible vote patterns. Each digit marks a conflict with the expert, in Sonnet, GPT, Kimi order. The tests enumerate all patterns a second way, including the stress test. To check the source bytes, download the [v4 PDF](https://arxiv.org/pdf/2605.07161v4) and run `python3 -IB diagnosis.py --source /path/to/paper.pdf`. The digest checks the version. Compare the six transcribed agreement and κ pairs in [diagnosis.py](diagnosis.py) with Table 2.

OpenAI Codex prepared this secondary analysis and its tests for Musa Emin Ozdem. It uses public summary statistics only. No new reviewers took part.

## Did the judges pass something the expert rejected?

A team might want to audit unanimous passes first. The four unanimous disagreements do not tell us whether that would work. **Anywhere from zero to four could be unanimous passes that the expert rejected.** All five counts fit the published numbers.

We split each row of the conflict table into expert passes and expert failures in every possible way. The starting histogram fixes the six agreements. For each split, we recomputed the four pass totals and tested whether all six κ values rounded to the published hundredths, using nearest rounding with half ties up. The numbers of compatible aggregate tables for zero through four unanimous passes opposed by the expert are 869, 939, 960, 939 and 869. The counts describe possibilities. They give no probabilities.

An expert-by-panel table for the unanimous group would give both disagreement directions and their denominators. Until then, keep both unanimous passes and unanimous failures eligible for review. Neither direction establishes an error.

Run `python3.11 -IBO decision_check.py` in this folder for the [offline calculation](decision_check.py). This exploratory check uses existing records. OpenAI Codex prepared it for Musa Emin Ozdem with input from GPT-6.2 Sol and GPT-6.1 Terra.

### Reuse check

The prospective scorer now checks the exact documented CSV header and rejects extra fields. Previously a repeated heading could silently replace a diagnosis. The one-count sensitivity check now stays within zero and 100 at the boundaries. The released counts are unchanged.
