# How much does the choice of faults matter?

**Musa Emin Ozdem · SREGym · 1 January 2027**

A reviewer has time to check one passing mitigation. Should the reviewer draw a record from the pile or choose a fault first? Those choices give different weight to a fault with many passing records.

Of the [93 passing mitigations on eleven faults](../recount.md), **69 followed a failed initial diagnosis**. A random record from that pile gives a 74.19% chance of drawing one. If the reviewer first chooses a fault uniformly and then draws one of its passing records uniformly, the [lowest possible chance is 53.95%](README.md). We know that limit even though the public counts leave the actual rate uncertain.

Suppose the reviewer gives some faults more attention. **If the most likely fault is at most 25% more likely than the least likely, the chance still exceeds half. At 50% more, that guarantee disappears.**

## A rule a reviewer can check before drawing

Divide the largest fault selection probability by the smallest. Every fault must have a positive probability. Within a fault, keep every passing record equally likely. The table shows the lowest chance of drawing a passing mitigation after a failed diagnosis, allowing any review mix up to the stated ratio.

| Largest probability divided by smallest | Lowest chance |
|---:|---:|
| 1.00 | 53.95% |
| 1.10 | 52.53% |
| 1.25 | 50.69% |
| 2,605 / 1,983 | 50.00% |
| 1.50 | 47.91% |
| 2.00 | 43.65% |
| 3.00 | 38.46% |

The guarantee holds **strictly below 2,605 / 1,983**, about 1.31367. At the boundary, a tie is possible. Above it, some allowed review mixes can fall below half. A particular mix above the boundary could still give a majority. The ratio alone no longer settles the question.

## The same 28 tickets give two different answers

**Hypothetical draw.** Put two tickets in a box for each fault. Give six faults a third ticket. Draw one of the 28 tickets, then draw a passing mitigation uniformly for that fault. The public [joint counts](../../bounds/joint.csv) tell us how many attempts on each fault passed both checks. We can use those counts to decide where the six extra tickets go.

| Give the extra tickets to the six faults with… | Lowest chance of a failed diagnosis | Majority guaranteed? |
|---|---:|---|
| The most joint passes | 47.91% | No |
| The fewest joint passes | 58.52% | Yes |

Both designs have the same largest-to-smallest ratio of 1.5. The first reaches the worst case in the earlier table. The second gives three tickets each to the two faults with no joint passes. On both, every passing mitigation followed a failed diagnosis. That difference matters when planning a review. Neither design measures the mix of incidents at work.

### Try a different review mix

From the repository root, use the first command to see the fault order. The next two run the designs above. Replace the eleven counts with any whole numbers, including zeros for faults left out. Give at least one ticket to one fault. Doubling every count leaves the answer unchanged.

~~~sh
python3.11 -IBO followup/robustness-check/sampling.py --order
python3.11 -IBO followup/robustness-check/sampling.py --tickets 3 3 2 3 2 2 3 2 3 3 2
python3.11 -IBO followup/robustness-check/sampling.py --tickets 2 2 3 3 3 3 2 3 2 2 3
~~~

The [ticket comparison](sampling-extension.md) came after the ratio calculation. Its two designs use the same totals. Without knowing the individual split counts, we cannot say which design would have produced a higher rate in the original records.

## A different way to measure a change

Start with equal probabilities of 1/11. The least probability that can move from one group of faults to another and allow a tie is **547/11,088**, about **4.93 percentage points**. Count the probability moved once. The six-versus-five ticket example above and this transfer use different constraints.

A synthetic example shows how. Give each fault 1,008 tickets. On one fault every passing mitigation followed a failed initial diagnosis. On another the share was one in five. Moving 547 tickets from the first to the second costs four fifths of 547/11,088. That is exactly the margin between the equal-weight floor and half.

Omitting a fault changes the question again. Two of the eleven had no joint pass. Since each contributed a passing mitigation, their rates are both 100%. Drop either and give the other ten equal weight. The floor becomes **49.34%**.

## What is known

The calculation uses the [published joint passes](../../bounds/joint.csv), the eight setting totals and two [reported facts](../recount.md). The eleven faults accounted for 69 passing mitigations after failed diagnoses. Each contributed at least one. The public margins alone cannot verify those two facts. We used the original counts and retained all recorded rows. The historical grading revision remains unresolved.

The two hotel image faults had already been set aside after inspecting the scores. These limits concern one draw from the remaining eleven. They give no estimate of fault frequencies in a service, changes in diagnosis before mitigation or recovery under renewed load. No new person or agent attempted these faults.

## How to reproduce the bounds

From the repository root, run the following with Python 3.11. The tests use the standard library. They rebuild the table, check the setting capacities and verify the exact boundaries with small examples.

~~~sh
python3.11 -IBO followup/robustness-check/test_sampling.py -v
~~~

[Exact results](sampling.csv) · [Local plan](sampling-plan.md) · [Calculation](sampling.py) · [Tests](test_sampling.py) · [Working paper](https://doi.org/10.5281/zenodo.25703136)

### Why checking a finite set is enough

Let `p_i = s_i / (s_i + j_i)` be the share on a fault. Here `s_i` counts passing mitigations after failed diagnoses and `j_i` counts joint passes. Each share is concave in its positive split count. For any fixed sampling probabilities the weighted mean is also concave.

As in the [equal-weight proof](method.md), every allowed allocation lies in the convex hull of the 55,440 placements of the five larger counts in the most concentrated profile. For each fixed review mix, a placement therefore does at least as poorly as any allowed allocation. We can minimize first over placements, then over mixes. Some placements might be impossible. Below we verify feasible examples that attain every reported minimum.

For a ratio limit `R`, rescale probabilities to weights between 1 and `R`. A mean below a candidate value `q` requires a negative weighted sum of `p_i − q`. To minimize this sum, put weight `R` on every term below zero and weight 1 on the rest. Sorting the shares leaves just twelve choices of where to switch weights. For a tie at half, divide the total excess above half by the total deficit below half. If no share falls below half, the placement cannot tie by finite reweighting.

For a transfer of probability `d`, the largest reduction in a mean is at most `d` times the difference between the largest and smallest shares. Two faults have share one. At the first tie, `d` is smaller than 1/11. A single donor therefore has enough probability to achieve that reduction.

### A second calculation with all fault identities

We independently bound the extra splits for all 2,048 subsets of faults using the eight settings, one compulsory split per fault and the [subset proof](method.md). We difference successive bounds along each ordering of the faults. A dynamic program compares all possible last faults for every subset. This retains the identities of faults with equal joint totals.

For each candidate floor `q` we minimize the sum of the smaller of `p_i − q` and `R × (p_i − q)` on each fault. This cost is concave in the split count and the verified minimum is zero. Below the ratio boundary the minimum at half is strictly positive. For the transfer boundary we minimize the uniform mean plus `d` times the smallest share, then subtract `d`. A second state records whether one fault has already received the extra weight. The verified minimum equals half.

For a specific ticket design we use the ticket counts as the weights in this same dynamic program. We also computed both examples with the simpler concentration profile. That relaxation gives the exact first floor. For the second it gives only 129/224, or 57.59%. Even that lower bound guarantees a majority. Keeping the fault identities raises the floor to 1,147/1,960, or 58.52%.

For every reported sharp minimum we check a synthetic allocation by integer flow through all eight settings and verify the weighted mean using exact fractions. The omission result also follows directly from the original floor by subtracting one from the sum of the eleven shares and dividing by ten. The certificates establish what the public constraints allow. They do not identify any withheld counts.

OpenAI Codex prepared the calculations and text for Musa Emin Ozdem. No independent human replication is claimed.
