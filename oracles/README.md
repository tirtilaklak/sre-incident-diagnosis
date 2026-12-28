# What does SREGym check after mitigation?

The [1.0 release](https://github.com/SREGym/SREGym/releases/tag/1.0) names the 90 paper problems. Its registry matches the [0508 manifest](https://github.com/SREGym/SREGym-website/blob/3e1bc26527af5c67a0fc23f74931336043c55b05/public/data/sregym-0508-problems.csv) exactly. The [later registry](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/problems/registry.py#L361-L388) retains 70 IDs and lists 20 retirements. The [Lite suite](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/problem_sets.py#L3-L21) overlaps the 90 by eight IDs. The release identifies a historical source snapshot. The precise checkout for each paper run is unknown.

| Cohort | IDs | Plain MitigationOracle | Plain AlertOracle |
|---|---:|---:|---:|
| 1.0, all 0508 | 90 | 34 | 18 |
| Later, still registered from 0508 | 70 | 17 | 14 |
| Later, retained source of retired IDs | 20 | 10 | 1 |
| Later, Lite | 17 | 0 | 0 |

These counts use exact top-level class names. Eleven of the 90 check lists change names. Behavior can also change under the same name. For example, [1.0](https://github.com/SREGym/SREGym/blob/8e993d4020eb611d13e1e1f254bb837714792316/sregym/conductor/oracles/mitigation.py#L35-L78) grades pod health after waiting for rollouts. The [later check](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/oracles/mitigation.py#L109-L166) also tests rollout completion and required resources. The [conductor](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/conductor.py#L386-L400) invokes mitigation evaluation without passing the submitted solution. No benchmark was run. These are counts of source assignments and support no estimate of repair or bypass rates.

## Reproduce

From this folder with Python 3.9+ and the standard library, run

```sh
python3 audit.py --fetch
python3 -m unittest -v
```

The first command fetches two pinned GitHub archives, verifies their commit identifiers and content hashes, and compares the roster with the pinned website CSV. It reads Python ASTs and fault manifests without importing or executing benchmark code. Use `python3 audit.py` for cached reruns. Optional `--check-live` compares IDs with the public website. Without cached sources, two source tests skip.

## Read the tables

[v1.csv](v1.csv) covers the 90 historical IDs. [current.csv](current.csv) includes those and nine additional Lite IDs. Filter by nonempty `lite_ref` for Lite, or nonempty `group` and `status=active` for the 70. [summary.json](summary.json) reports overlapping subsets separately. Append a source reference to `https://github.com/SREGym/SREGym/blob/{commit}/`. Use `registry_commit` for the registry reference only. Retired IDs use old factory arguments to identify surviving implementations. They are unavailable through the later registry.

The resolver checks port and SLO names for collisions, follows imports and single inheritance, selects the application default and relevant constructor branches, and expands compound checks in order. Pipes align checks and evaluate methods. Unsupported assignments fail the build. The scope excludes other registered problems.

Code and annotations are AI-assisted. [rubric.py](rubric.py) assigns one descriptive category per check list from the evaluated success condition. Health covers Kubernetes status and resource presence. Configuration captures selected field tests. Connectivity includes DNS, TCP and PING. Application requires application responses or workload evidence. Resilience includes induced rollouts, replacement or replay. Alerts and CPU summarize their respective monitoring signals. Mixed cases retain details in `observes`. These judgments have no independent inter-rater validation.

[actions.py](actions.py) records selected hypotheses. “Persists” means restarting a workload leaves the injected setting in place. “Plausible” identifies a reason restart might clear it. Unknown means unassessed. Template restoration assumes a trusted pre-fault copy because some injections recreate the Deployment and may lose revision history.

### The two correlated image problems

Both Hotel cases use the same [1.0 injector](https://github.com/SREGym/SREGym/blob/8e993d4020eb611d13e1e1f254bb837714792316/sregym/generators/fault/inject_app.py#L357-L372) and [later sequence](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/generators/fault/inject_app.py#L425-L440). Each scales targets to zero, changes the first container image and sets one replica. The [eight application Deployments](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/problems/faulty_image_correlated.py#L11-L54) and [six MongoDB Deployments](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/problems/update_incompatible_correlated.py#L10-L58) are disjoint. Their intended manifestations differ, from startup failure to database incompatibility. The [October 4 retirement](https://github.com/SREGym/SREGym/pull/999) removed the first ID from active registration. The [October 18 change](https://github.com/SREGym/SREGym/pull/1107) strengthened the image check. The dates refer to separate merges in 2026. Neither establishes the exact grader behind any original trial.

[1.0 grading](https://github.com/SREGym/SREGym/blob/8e993d4020eb611d13e1e1f254bb837714792316/sregym/conductor/oracles/incorrect_image_mitigation.py#L13-L34) checks that each injected image string has changed. [Later grading](https://github.com/SREGym/SREGym/blob/de01eed56e5d1bd5dcc65445f971f1ba9c8e0c97/sregym/conductor/oracles/incorrect_image_mitigation.py#L14-L111) normalizes references and requires stable rollouts and restart counts for 30 seconds. Neither performs a transaction. A fixed reconciliation of the 14 clean image references could remove either mutation. A meaningful experiment would still need trusted baseline digests, verified replicas, data integrity checks and user requests.
