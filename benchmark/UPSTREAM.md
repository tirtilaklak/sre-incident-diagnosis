# Proposed optional record for the next exposure

**Prototype only. No submission or acceptance.** The public MeldHQ submission 1298 belongs to another team. This proposal changes no leaderboard grades.

## Proposed scope for maintainers

An operator can see that mitigation passed without knowing what the agent now expects. Would an opt-in sidecar collected after mitigation and before feedback help evaluate that decision? Preserve the original phases ledger byte for byte. Write a separate redacted record with the attempt identity, ledger checksum, monotonic action history and its coverage, optional final explanation, predicted outcome and independent transaction result. Default to disabled. Missing history leaves timing and any dependent score unverified. Keep an evaluation failure separate from a failed mitigation.

The [reader and synthetic fixture](README.md) demonstrate the interface off cluster. Do not add permissions, upload paths, grade changes or a new mandatory agent action. A first proposal should ask about the format and evidence boundary only. The [forecast study](../decision/forecast-preregistration.md) would need separate approval and registration.

## Evidence required before submission

Follow [SREGym’s contributor rules](https://github.com/SREGym/SREGym/blob/main/CONTRIBUTING.md#rules-and-guidelines-on-ai-usage). AI assisted this implementation. A human must inspect and test it before a contribution. No human sign-off exists here.

1. A human tester records their name, UTC date, upstream and local commit IDs, platform and exact commands. Run the example and unit tests in the [reader instructions](README.md). Compare against the unmodified grader output and capture the checksum of the ledger before and after.
2. On an authorized disposable instance, try both disabled and enabled collection. Preserve redacted before/after events for a no-write case, a write before diagnosis, a write after the final explanation, a partial log and an evaluation exception. Confirm the original score never changes. Confirm the late write and exception fail and incomplete history withholds derived grades.
3. Have a separate human reconcile controller writes against the independent transaction record and document deviations. Remove credentials, customer data, prompts and live traces from any example. Report limitations and obtain permission before sharing.

The acceptance record requires links to the actual issue or pull request, review decision, merge commit and released version as applicable. Until then cite only the local prototype.
