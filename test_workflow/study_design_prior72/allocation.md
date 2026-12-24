# Opus’s allocation and decision rules

[Decision brief](README.md) · [Pilot assignments](pilots.csv) · [Scored assignments](layout.csv) · [Offline schedule generator](layout.py)

## Run order once authorized

| Stage | Assignments | Rule |
| --- | ---: | --- |
| Difficulty pilot | 6 | Plain Codex, one attempt on each of six separate pilot missions. Continue only with 2, 3 or 4 passes. Otherwise revisit the workload and use new pilot missions. |
| First scored round | 36 | Twelve fresh missions × A, B and C. Stop if plain passes at least 11 of 12, or if all three setups combined pass at most 3 of 36. Report the stop and all results. |
| Second scored round | 36 | Repeat all 36 settings with independent conversations and fresh checkouts. No earlier outputs, patches or evaluator feedback transfer. |

At most **72 scored attempts and 6 unscored pilots**, exclusive of validation and follow-up studies. Zero have started under this version. An early stop gives descriptive evidence only. The old C1 calibration and Experiment 1 are excluded.

Choose missions and freeze all inputs before viewing scores. Randomize within each round. The [layout generator](layout.py) uses Python 3.12 and seed 24122026 for an auditable proposed order. Bind mission slots to distinct, locked manifests before launch. Pin model build, CLI, medium effort, default compaction, permissions, helper limits, budget, owner messages, evidence, map, brief, grader and analysis. Use isolated sessions and worktrees. Keep concurrency consistent and record service drift, retries, cache usage and resource contention.

## Score each mission once

For B versus A and C versus A separately, count verified passes on each mission over its two fresh attempts. A higher pass count wins that mission. Equal counts are ties. Report wins, losses and ties out of 12. Never count the two attempts or the individual checks as independent missions.

| Lost missions | Wins required against plain |
| ---: | ---: |
| 0 | At least 6 |
| 1 | At least 8 |
| 2 | At least 10 |
| 3 or more | No qualifying result |

These are Opus’s proposed operational thresholds. A tie does not demonstrate equivalence. Do not adopt an alternative that fails its threshold. If both qualify, report both contrasts separately. The study does not test their combination.

V1 must also lower peak lead context on at least 10 of 12 missions **and** use no more team tokens per verified delivery than plain Codex. Use the mean of the two per-attempt lead peaks within each mission to resolve the context comparison. Use total team input plus output across all assigned, valid attempts, including failures, divided by verified deliveries. Also publish input and output separately. Zero deliveries or incomplete critical telemetry leaves the efficiency criterion unestablished. These aggregation conventions operationalize the recommendation and must be frozen before scoring.

The sample is intended to identify large practical differences. It cannot establish small improvements or generalize automatically to other products. Preserve every failed attempt, including timeouts. Keep an invalid infrastructure event separate pending blinded review. No performance-based retries.

## Authorization boundary

A CSV row is a planning slot. Neither the spreadsheet nor the script can run a benchmark. The historical queue cannot enforce this design. Replace its dispatch logic in a versioned runner before launch. Do not lower or override the old pressure gate. The separate workflow comparison has its own approval and budget boundary.
