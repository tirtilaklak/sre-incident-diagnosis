# How far can a review depart from equal sampling?

**Local plan · 1 January 2027 · Musa Emin Ozdem**

We know the results of the [equal-weight analysis](README.md) and its deletion and coverage checks. This is an exploratory extension. The local plan and its digest precede the new numerical tests. They have no independent timestamp.

Keep the [reported aggregates](../recount.md), [public joint counts](../../bounds/joint.csv) and [same eleven faults](method.md) fixed. No new attempts, labels, participants or private inputs enter this analysis.

First choose one of the eleven faults. Then draw uniformly from the passing mitigations on that fault. The outcome is a failed initial diagnosis. Call the eleven sampling probabilities the review mix. We will find how uneven this mix can be while the chance of the outcome stays strictly above half in every allocation allowed by the published constraints.

1. Vary the ratio of the most likely fault to the least likely. Find the smallest ratio allowing a tie. Check ratios 1, 1.1, 1.25, 1.5, 2 and 3. For each, bound the lowest share. Evaluate exact fractions before rounding.
2. Separately find the smallest total probability that can move away from equal weights to permit a tie. Count probability moved once. Check whether a single transfer between two faults attains the threshold. Ask what happens when a reviewer omits one of the two faults where no attempt passed both checks and samples uniformly among the remaining ten.
3. Use the concentration limits to bound every allocation. Verify the result by a separate calculation that retains fault identities. Test attainability against the setting capacities by integer flow, using synthetic examples only. If a bound cannot be matched, mark it as a bound without claiming equality. Keep hypothetical sampling separate from actual frequencies.
4. Preserve the original equal-weight answer and the pooled per-pass fraction. No calculation purports to predict an incident, explain a cause or describe a human decision.
