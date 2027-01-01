# Why both endpoints are possible

Write `j` for the number of attempts on a fault that passed both grades and `s` for those passing mitigation after a failed diagnosis. The objective is the average of `s/(s+j)` over the eleven faults. The [joint counts](../../bounds/joint.csv) sum to 24. The [reported constraints](../recount.md) give a total of 69 for `s` and a minimum of one on each fault. The [plan](plan.md) preceded this calculation locally, with no independent timestamp.

## Lower limit

Read the row for 69 in the [concentration table](../concentration.csv). At most 22 of the 69 can lie on any one fault, 39 on any two, 52 on any three and 60 on any four. On five the table allows 66. Requiring one on each remaining fault brings that down to 63. Repeat the coverage check for each subset size.

The resulting cumulative limits have successive differences

~~~text
22, 17, 13, 8, 3, 1, 1, 1, 1, 1, 1.
~~~

Every possible vector of counts, sorted from highest to lowest, has running sums no larger than these and the same total. It therefore lies in the convex hull of the permutations of this vector. To see why, take any linear score and sort its weights in descending order. Pairing the largest counts with the highest weights maximizes the score. Writing that score as a sum of prefixes times successive weight differences plus the last weight times the total gives the bound for every linear score. No separating plane can put an allowed vector outside the hull.

For fixed `j`, the fraction `s/(s+j)` is concave for positive `s`. Its mean at a mixture of vectors is at least the smallest mean at any component. Enumerating the 55,440 placements of the five larger counts gives a lower bound of **7477/13860**. Some placements are impossible. A separate check below finds a feasible one at this value.

The second calculation keeps the identities of all 2,048 subsets. For any subset, its capacity is bounded by the sum over settings of the smaller of the setting’s split count and the subset’s unused slots. Repeat including the image pair and subtract its three splits. Take the smaller bound. This independently recovers the concentration table for 69.

For a retained total, cap those bounds at that total and reserve one count per fault. A subset’s remaining count cannot exceed any superset’s remaining bound. Take the minimum over supersets. For each ordering, use these limits on successive prefixes and difference them. The linear-score argument above still works, now taking the prefixes in the order of the score’s weights. The program minimizes the resulting mean by trying each possible last fault for each subset and reusing the optimum for the smaller subset. The two methods agree throughout.

## Upper limit

Start with one split per fault. Each additional split increases that fault’s share by `j/((s+j)(s+j+1))`. These increments never increase as more splits go to that fault. Take the largest 58 increments across the eleven. A second calculation tries all ways to distribute the extras by total and number of faults considered. Both temporarily ignore setting limits. The upper bound is **636001/792792**.

## Feasibility and strict majorities

For each synthetic example in [the code](check.py), send a setting’s split count through its fault cells to the proposed column totals. Each cell has three slots less the joint passes already there. The two image columns can be combined within a setting because only their joint total of three splits is constrained across settings. Integer flow fills all 72 splits. Diagnosis-only and neither outcomes can fill the remaining slots in each setting in any order consistent with its margins. This proves attainability under the stated constraints without reconstructing observed rows.

If only two faults had more splits than joint passes, those two could account for at most 39 splits. The rest could contribute at most 24, even giving them every joint pass. That makes 63, short of 69. The program checks examples with exactly three and exactly eleven strict majorities.

The sensitivity analysis holds the original joint counts fixed. For each total from 60 through 69, the program checks that deleting counts from a feasible example attains the new lower bound. The calculation assumes nothing about which records carried flags. Extra restrictions on flag locations could rule out some deletions.

## How much coverage does the bound need?

This exploratory calculation was added on 1 January 2027 after the original analysis. Keep 69 splits and every joint count fixed. Two faults have no joint passes. Both need at least one split for a passing mitigation to exist. Each of the other nine can have zero splits without making its denominator zero.

For a minimum coverage of ten faults, try each of the nine faults that could lack a split. For a minimum of nine, try each of the 36 possible pairs. A fault allowed zero can still have a positive count. For the weakest rule, require only that every denominator be positive. This leaves two mandatory faults.

The calculation uses the subset argument above. Reserve one split for each mandatory fault. For every subset subtract its reserved count from its capacity. Bound the remaining extras by the smallest such limit over all supersets. The resulting limits increase weakly with inclusion. In each ordering, assign differences of successive limits as extras and add back the reserves. These artificial counts are nonnegative, respect every minimum and sum to 69. The prefix argument bounds every feasible vector by the convex hull of these assignments, even if an assignment violates some other constraint. Each share is concave wherever its denominator is positive. It therefore suffices to minimize over the assignments to get a lower bound.

The program checks each minimum with a separate feasible example using the original eight settings and integer flow. Replacing each subset capacity with the largest capacity for its size alone gives the same minimum for coverage eleven and ten, but a strictly lower one for nine and two. Preserving fault identities matters for those last two cases. All examples are synthetic.
