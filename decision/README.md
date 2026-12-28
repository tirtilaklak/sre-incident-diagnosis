# When is another check worth buying?

Forty requests a second fit under a limit of 80. Twenty new requests have just caused the service to reject 20 of 100 offered requests. The incident lead pauses the new group. Both explanations predict a healthy service now.

* A launch backlog sent forty duplicate requests once. A fresh group adds twenty requests.
* A client still sends two redundant retries per new request. A fresh group adds sixty.

Count one fixed interval at a time. The initial offer is 100 under either cause. The next rollout step increases exposure from zero new requests to twenty. The two totals are 60 and 100. Nothing injects another fault.

The model gives the backlog probability 0.6 and retries 0.4. Rebuilding workers or switching to identical spare workers follows an external schedule. Neither changes the client mechanism. At 60 seconds both pools have the same capacity, load, accepted and rejected counts, remaining time and cost. Under each assigned operation the recorded history has probability one given either world. Its likelihood ratio is one. At launch, each new order ID appears three times in **both** cases. Counting copies of these IDs cannot tell you whether the extras came from a queue or a retrying client. The simulation records origin for the test harness and hides it from the responder. A trustworthy origin trace could separate the causes immediately.

The paid check instead sends a fresh group of twenty distinct orders through the same client in isolation, with no launch backlog. Count all request attempts before deduplication. Add that demand to the stable background of 40 once. A total of 60 fits, and 100 exceeds the limit. Hold if the check predicts overload or exposes duplicate orders. This model tracks attempts only. It cannot establish whether duplicate orders were actually fulfilled. Check that separately with the transaction system in a real incident.

Run `python3 -B decision/replay.py`. The [80 state rows](states.csv) enumerate every nonzero combination of world, operation, evidence, fee and rule. The [60 decisions](policies.csv) give exact expectations. They are arithmetic checks of a stipulated queue model. No agent was evaluated. [Try three decisions](../demo/index.html) by opening the file locally. The lesson simplifies the story to focus on the check price.

| Information | Go | Hold | Buy a perfect replay | Best action |
|---|---:|---:|---:|---|
| 40% risk of overload | 4 | 6 | 1 | Check |
| Same risk, expensive check | 4 | 6 | 5 | Go |
| Exact replay already showed overload | 10 | 0 | 1 | Hold |
| Exact replay already showed spare capacity | 0 | 10 | 1 | Go |

Mistakes cost 10 teaching units each. The perfect replay reveals the exact next load and the rule acts on it. Any real deployment must specify asymmetric losses, delay, guardrails and imperfect tests. With false-Go loss G, false-Hold loss H and unsafe probability p, the best direct loss is min(pG, (1−p)H). A perfect check is worth less when one decision dominates. An imperfect check also incurs the expected loss of decisions after observing its result.

## Before any model evaluation

[Proposed protocol](protocol.md) · [Companion record](../benchmark/README.md). The comparison isolates the procedure label and its description under matched recovery. It does not identify an effect of recovery, a deployment intervention, or an agent's beliefs from the toy model.
