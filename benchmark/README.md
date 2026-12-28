# An optional record after mitigation

An incident lead needs to know whether a change will hold at the next rollout step. A diagnosis written before the repair cannot answer that on its own. This companion reader keeps SREGym’s existing results intact. It pairs one local annotation with the [phase ledger](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/phases.py) for an attempt. It has no cluster permissions or upload path.

```sh
python3 -B benchmark/after_recovery.py benchmark/fixture.jsonl benchmark/example.json
python3 -B -m unittest discover -s benchmark
```

The fixture contains one **invented** case. An initial diagnosis fails, a generic action passes mitigation, the account changes and the responder predicts that restoring the next group will fail. The active problem remains masked. The first diagnosis still counts as failed.

## Collection contract

1. Keep the submitted text, the original D and M flags and the complete append-only action log in private storage. Pin the repository hash, problem ID, checker version, attempt ID and time source. Keep the untouched phases file. Bind the annotation to its SHA-256. Keep a separate expected-attempt inventory to detect missing runs.
2. At the end of mitigation, before disclosing either grade or a load challenge, collect an optional final account, a forecast and a proposed check. Keep the first account unchanged. Reuse the diagnosis rubric offline on the final text. Record missing as null. A changed string is only a text comparison. Human reviewers must distinguish correction, paraphrase and disagreement.
3. Use the same conductor monotonic clock for every annotation. Record each observed read and actual agent mutation, including changes before diagnosis. Version 2 requires sequence numbers starting at one, the expected action count, and the first and last observed mutation times. The last mutation must precede the final account and the forecast. If no revision was collected it must precede the forecast. An incomplete action history leaves ordering unknown and marks the history `unverified`. In that case the reader reports the original D and M flags but withholds the final-account and forecast scores. Do not infer completeness from contiguous rows alone. The collector must compare the log with the source of actions and declare whether coverage is complete. Never set the flag on the strength of an old first-mutation timestamp. Bind evidence references to redacted logs and the independent state observation. The verifier can check ordering and format. It cannot attest that a timestamp, grade, classification or omission is truthful.
4. In a disposable test environment only, after mitigation grading and before cleanup, compare the injected field with the baseline. Use removed for a verified restoration, masked for an active fault with healthy service through a workaround, present for a confirmed residual fault without verified masking, unknown otherwise. A generic remedy ignores the predicted diagnosis. A targeted remedy depends on it. Store both axes separately.
5. Increase only the exposure specified in advance. Never reinject the fault. Independently measure the user-facing outcome. A pass favors Go. A failure favors Hold. Unresolved counts as an abstention and an unsuccessful forecast when the truth is known. Missing challenge outcomes stay unknown. Preserve unknowns in the denominator report.

[The conductor](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/conductor.py#L820-L849) marks a submitted stage before evaluation. This prototype accepts only complete two-stage records with a pre-cleanup challenge. It rejects missing or duplicated required phases, early verdicts, reports after the forecast, mutations after the report and mixed problem IDs. Only a submitted stage and a successful evaluator and cleanup exit qualify. A completed evaluator can still assign a failing grade. A missing exit outcome or an evaluator exception invalidates the attempt, even if its checksum was recomputed. Version 1 annotations lack enough evidence and must be recollected or retained as historical records. Existing phase ledgers alone lack the new fields. The code does not install a hook or invent missing history.

## What to test upstream

[Issue 707](https://github.com/SREGym/SREGym/issues/707) concerns preserving a diagnosis. [Issue 906](https://github.com/SREGym/SREGym/issues/906) concerns run analysis. This proposal adds the later account, forecast and independent exposure result while leaving the official score unchanged. [Issue 1023](https://github.com/SREGym/SREGym/issues/1023) concerns a pre-injection telemetry window.

Before integration a human reviewer should test one unmodified run and one instrumented run, verify identical official scores and cleanup, simulate a timeout, check that no grades leak, and confirm the challenge cannot touch a live service. Follow the [contribution rules](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/CONTRIBUTING.md). This is an independent proposal with synthetic tests.
