# V1.5 follow-up

**5/5 verified** on four distinct tasks. Downloads appears twice because the lead used both compaction settings. Each row used the earlier ticket, common specification, grading and host. The new attempts ran later under different concurrent load.

[Original prompt](../../research/v1.md) · [V1.5 prompt](../../v1_5/research.md) · [Raw results](raw_results.csv) · [Full pair data](comparisons.csv) · [Audit](audit.csv)

## V1.5 versus V1 without a map

The report case had a guided V1 run only. The migration had no V1 run. Several prompt clauses changed together. This cannot attribute an effect to one engineer.

Each cell shows **V1.5 / earlier run**. Peak is the largest lead request, team input includes cached history and seconds include verification.

| Task | Compaction | Peak tokens | Team input | Output | Seconds | Pass |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Order edits | default | 19,145 / 17,024 | 385,149 / 310,459 | 5,493 / 5,044 | 201.1 / 176.3 | Yes / Yes |
| Downloads | default | 19,434 / 27,887 | 495,445 / 1,008,736 | 9,368 / 12,877 | 313.1 / 401.5 | Yes / Yes |
| Downloads | early | 18,219 / 18,379 | 453,459 / 542,407 | 9,686 / 9,179 | 341.3 / 343.6 | Yes / Yes |

## V1.5 versus plain Codex

Each cell shows **V1.5 / earlier run**. Peak is the largest lead request, team input includes cached history and seconds include verification.

| Task | Compaction | Peak tokens | Team input | Output | Seconds | Pass |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Order edits | default | 19,145 / 16,895 | 385,149 / 241,461 | 5,493 / 5,011 | 201.1 / 180.5 | Yes / Yes |
| Sales reports | early | 17,841 / 17,727 | 456,151 / 365,131 | 11,738 / 9,186 | 413.8 / 327.7 | Yes / Yes |
| Schema migration | default | 19,457 / 17,668 | 341,926 / 296,486 | 4,643 / 5,433 | 172.0 / 182.2 | Yes / Yes |
| Downloads | default | 19,434 / 22,206 | 495,445 / 517,492 | 9,368 / 9,881 | 313.1 / 304.6 | Yes / Yes |
| Downloads | early | 18,219 / 18,366 | 453,459 / 469,352 | 9,686 / 10,899 | 341.3 / 381.5 | Yes / Yes |

## V1.5 versus V1 with a map

These comparisons change the research instructions and remove the map. Order edits and schema migration have no guided V1 run.

Each cell shows **V1.5 / earlier run**. Peak is the largest lead request, team input includes cached history and seconds include verification.

| Task | Compaction | Peak tokens | Team input | Output | Seconds | Pass |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Sales reports | early | 17,841 / 18,436 | 456,151 / 786,719 | 11,738 / 12,552 | 413.8 / 471.2 | Yes / Yes |
| Downloads | default | 19,434 / 25,289 | 495,445 / 914,550 | 9,368 / 12,429 | 313.1 / 392.7 | Yes / Yes |
| Downloads | early | 18,219 / 18,323 | 453,459 / 530,342 | 9,686 / 9,411 | 341.3 / 358.1 | Yes / Yes |
