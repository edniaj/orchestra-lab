# Half-size exploratory study · allocation and stopping rules

[Decision brief](README.md) · [V2 pilot assignments](../experiment_2/opus/study_v2.py#L44-L54) · [Original pilots](pilots.csv) · [Scored assignments](layout.csv) · [Offline schedule generator](layout.py)

**Updated authorization.** the owner approved the [revised grader and fresh pilots](../experiment_2/opus/revision-v2.md). P02, P04 and P06 replace the completed P01, P03 and P05 difficulty check. Launch only the first scored round if the three fresh outcomes meet the criterion. No retries or second round in this budget. The [offline analysis](../experiment_2/opus/ANALYSIS.md) evaluates eligibility only.

## Planned stages

| Stage | Assignments | Rule |
| --- | ---: | --- |
| Difficulty pilot | 3 | One unscored A attempt on each pilot. One or two passes meet the criterion. With zero or three, revisit difficulty and use fresh pilot missions in any new pilot study. |
| First scored round | 18 | Six new missions × A, B and C. Stop if A passes all 6 or if the three setups combined pass at most 1 of 18. Report every outcome. |
| Deferred second scored round | 18 | Outside the current authorization and attempt limit. Any future repeat would need fresh conversations, checkouts and a separate budget decision. |

These cutoffs are local adaptations for the smaller sample. The [original Opus rules](../study_design_prior72/allocation.md) applied to six pilots and 72 scored slots. Evaluate each stage only after all its outcomes are valid. Resolve pending incidents before interpreting the gates. Never pool pilots, Experiment 1, the retired C1 calibration or later studies with these scores.

| Domain | Unscored A pilot | Scored missions in each round |
| --- | --- | --- |
| Stock | P02 | M01, M02 |
| Finance | P04 | M05, M06 |
| Service | P06 | M09, M10 |

Choose missions and freeze all inputs before viewing scores. Randomize within each round. The [layout generator](layout.py) uses Python 3.12 and seed 24122026 for an auditable proposed order. Bind mission slots to distinct, locked manifests before launch. Pin model build, CLI, medium effort, default compaction, permissions, helper limits, budget, owner messages, evidence, map, brief, grader and analysis. Use isolated sessions and worktrees. Keep concurrency consistent and record service drift, retries, cache usage and resource contention.

## Score each mission once

Compare B with A and C with A separately, matching on mission and repeat. After both rounds, count each setup’s verified deliveries on each mission out of two attempts. More deliveries win the mission. Equal counts tie. Report wins, losses and ties out of six for each comparison. A tie cannot establish equivalence. Keep individual checks and repeat attempts grouped under their mission.

Average the two per-attempt lead token peaks for each setup and mission. Count missions with a strictly lower average than A and show the number with complete data. For each setup, divide total team input plus output across all valid scored attempts, including failures, by verified deliveries. Report input and output separately. Zero deliveries or missing measurements leave the corresponding ratio unknown.

**Even a complete study is exploratory.** Six missions support a description of these results. There is no adoption threshold or [automatic compaction follow-up](stress.md). Mark incomplete comparisons inconclusive. Preserve all failures, including timeouts. Handle infrastructure incidents under the [scorecard](grading.md). No performance-based retries.

## Authorization boundary

The CSVs are static planning records. Their `PAUSED` field records the schedule’s initial state. Neither schedule generation nor a favorable gate result starts a run. Keep the historical queue and pressure gate intact. The [separate workflow evaluation](comparison.md) needs its own budget and launch approval.
