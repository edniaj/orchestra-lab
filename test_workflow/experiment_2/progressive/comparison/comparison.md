# Guidance rerun across 3 missions

**The six guided workflows passed 18/18 on the rerun, compared with 16/18 originally.**
Plain Codex repeated unchanged and passed 3/3 after 3/3 originally.

Codex with guidance (B) started with a root map only. V1, V1.5, Ryan, pstack and Dex started without a map. All six received the new root and directory guides on the rerun. Plain Codex (A) received neither in either round.

[Workflow totals and differences](comparison.csv) · [Matched attempts](pairs.csv)

## Passes and efficiency

| Workflow | Original passes | Rerun passes | Kept | Gained | Lost | Original score | Rerun score | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dex | 3/3 | 3/3 | 3 | 0 | 0 | 99.86 | 96.20 | -3.66 |
| V1.5 | 3/3 | 3/3 | 3 | 0 | 0 | 93.37 | 95.00 | +1.62 |
| pstack | 2/3 | 3/3 | 2 | 1 | 0 | — | 94.64 | — |
| Plain Codex | 3/3 | 3/3 | 3 | 0 | 0 | 97.60 | 91.28 | -6.32 |
| V1 | 3/3 | 3/3 | 3 | 0 | 0 | 84.76 | 79.42 | -5.34 |
| Codex with guidance | 3/3 | 3/3 | 3 | 0 | 0 | 95.12 | 79.27 | -15.85 |
| Ryan | 2/3 | 3/3 | 2 | 1 | 0 | — | 76.76 | — |

Only workflows passing every mission earn an efficiency score out of 100. Each round sets its own reference using the lowest mean lead peak and lowest total team input among eligible workflows. Each reference is divided by the workflow’s value. The weights are 4/7 for peak and 3/7 for input. Changes in the eligible group can move the scores.

## Change from the original attempts

| Workflow | Peak (pp) | Input | Input (%) | Uncached | Output | Elapsed (s) | Bugs caught, original → rerun |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Dex | -0.94 | -707,598 | -8.8 | -21,518 | +139 | +2,612.4 | 39/49 → 41/49 |
| V1.5 | -2.32 | -751,829 | -8.7 | +16,065 | +1,897 | +2,560.7 | 31/49 → 41/49 |
| pstack | -0.82 | -1,749,457 | -17.3 | -96,350 | -10,685 | +2,111.2 | 42/49 → 48/49 |
| Plain Codex | -0.02 | -898,459 | -10.6 | +7,047 | -2,379 | +2,919.7 | 33/49 → 40/49 |
| V1 | -0.16 | -1,060,469 | -10.4 | -67,627 | -8,040 | +1,271.9 | 41/49 → 42/49 |
| Codex with guidance | +1.45 | +208,297 | +2.3 | -5,902 | -2,941 | +2,442.6 | 38/49 → 38/49 |
| Ryan | -1.07 | -1,453,835 | -12.9 | -47,544 | -6,660 | +1,948.5 | 37/49 → 36/49 |

Changes subtract original values from rerun values. Lower resource use gives a negative number. Peak is the average of each mission’s largest lead input divided by its window. The change is in percentage points (pp). Both Dex leads count. Token and elapsed totals include failed attempts, helpers and grading time where applicable. Input includes cached history. Elapsed seconds add across concurrent attempts. Bug counts pool all seeded defects. Time and bug coverage carry no score weight.

## How the changes compare with plain Codex

Each row subtracts the change for plain Codex on the same missions. A positive pass difference means the workflow gained more passes or lost fewer.

| Workflow | Pass difference | Peak difference (pp) | Input difference | Bugs caught difference |
| --- | ---: | ---: | ---: | ---: |
| Dex | +0 | -0.92 | +190,861 | -5 |
| V1.5 | +0 | -2.30 | +146,630 | +3 |
| pstack | +1 | -0.80 | -850,998 | -1 |
| V1 | +0 | -0.14 | -162,010 | -6 |
| Codex with guidance | +0 | +1.47 | +1,106,756 | -7 |
| Ryan | +1 | -1.05 | -555,376 | -8 |

The CSV also compares each rerun directly with plain Codex and guided Codex. There was one attempt per workflow and mission in each round. The missions share applications. Ordinary variation between runs and changes in concurrent load could account for differences. These comparisons cannot isolate the effect of guidance. A dash or empty CSV field marks an unavailable measurement or an ineligible score.
