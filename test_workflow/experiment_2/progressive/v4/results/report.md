# Seven setups on Tryton and Django

**21 verified first attempts from 21 starts.** 21 of 21 planned slots have valid outcomes. Each setup had one slot per mission, medium reasoning and default automatic compaction. Only plain Codex ran without the root and local maps. Use Codex + guides as the reference for workflows with identical navigation. Time has zero weight. These three missions support descriptive comparisons only.

[Interactive comparison](index.html) · [Setup totals](arm_summary.csv) · [Mission pairs](paired.csv) · [Launches](raw_results.csv) · [Calls](usage_events.csv)

## First attempts

| Workflow | Starts | Valid | Mean lead peak | Team input | Uncached | Output | Helpers | Notes | Mean verified time | Private | Defects caught | Passes / starts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain Codex | 3 | 3 | 14.28% | 7,611,658 | 297,345 | 56,773 | 14 | 0 | 2,511 s | 95/95 | 40/49 | 3/3 |
| Codex + guides | 3 | 3 | 15.84% | 9,193,419 | 211,395 | 48,120 | 6 | 0 | 2,387 s | 95/95 | 38/49 | 3/3 |
| V1 | 3 | 3 | 15.88% | 9,123,462 | 226,102 | 51,011 | 9 | 12 | 2,332 s | 95/95 | 42/49 | 3/3 |
| V1.5 | 3 | 3 | 12.96% | 7,875,641 | 247,399 | 51,659 | 10 | 0 | 2,397 s | 95/95 | 41/49 | 3/3 |
| Ryan | 3 | 3 | 16.00% | 9,782,045 | 208,060 | 47,475 | 6 | 0 | 2,203 s | 95/95 | 36/49 | 3/3 |
| pstack | 3 | 3 | 12.50% | 8,373,721 | 418,234 | 73,348 | 32 | 0 | 2,508 s | 95/95 | 48/49 | 3/3 |
| Dex | 3 | 3 | 13.39% | 7,326,568 | 310,498 | 60,923 | 15 | 0 | 2,310 s | 95/95 | 41/49 | 3/3 |

Work totals cover valid outcomes including failures. Team input sums lead and helper calls, counting repeated history and cached input once per call. The lead peak is the largest single lead input divided by that call’s reported capacity, averaged across missions. Dex includes both lead sessions when present. Verified time includes grading. Dashes indicate unavailable values.

## Same-mission differences

Subtract the reference from the workflow. Work differences are means over valid pairs. Delivery differences count passes across three missions. Brackets give worst and best possible differences with unresolved outcomes. Every incomplete comparison is inconclusive.

| Workflow | Reference | Valid pairs | Both passed | Lead peak Δ (tokens) | Team input Δ | Output Δ | Defects caught Δ | Pass Δ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Codex + guides | Plain Codex | 3 | 3 | +4,021.7 | +527,253.7 | -2,884.3 | -0.7 | +0 |
| V1 | Plain Codex | 3 | 3 | +4,124.0 | +503,934.7 | -1,920.7 | +0.7 | +0 |
| V1.5 | Plain Codex | 3 | 3 | -3,410.3 | +87,994.3 | -1,704.7 | +0.3 | +0 |
| Ryan | Plain Codex | 3 | 3 | +4,438.7 | +723,462.3 | -3,099.3 | -1.3 | +0 |
| pstack | Plain Codex | 3 | 3 | -4,591.7 | +254,021.0 | +5,525.0 | +2.7 | +0 |
| Dex | Plain Codex | 3 | 3 | -2,289.3 | -95,030.0 | +1,383.3 | +0.3 | +0 |
| Codex + guides | V1 | 3 | 3 | -102.3 | +23,319.0 | -963.7 | -1.3 | +0 |
| V1.5 | V1 | 3 | 3 | -7,534.3 | -415,940.3 | +216.0 | -0.3 | +0 |
| Ryan | V1 | 3 | 3 | +314.7 | +219,527.7 | -1,178.7 | -2.0 | +0 |
| pstack | V1 | 3 | 3 | -8,715.7 | -249,913.7 | +7,445.7 | +2.0 | +0 |
| Dex | V1 | 3 | 3 | -6,413.3 | -598,964.7 | +3,304.0 | -0.3 | +0 |
| V1 | Codex + guides | 3 | 3 | +102.3 | -23,319.0 | +963.7 | +1.3 | +0 |
| V1.5 | Codex + guides | 3 | 3 | -7,432.0 | -439,259.3 | +1,179.7 | +1.0 | +0 |
| Ryan | Codex + guides | 3 | 3 | +417.0 | +196,208.7 | -215.0 | -0.7 | +0 |
| pstack | Codex + guides | 3 | 3 | -8,613.3 | -273,232.7 | +8,409.3 | +3.3 | +0 |
| Dex | Codex + guides | 3 | 3 | -6,311.0 | -622,283.7 | +4,267.7 | +1.0 | +0 |

## All planned slots

| Mission | Workflow | Peak / capacity | Lead input | Helper input | Cached | Team input | Output | Compactions | Elapsed | Private | Defects caught | Outcome |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Stock | Plain Codex | 35057/258400 | 1,566,665 | 299,669 | 1,789,780 | 1,866,334 | 16,367 | 0 | 2,695 s | 33/33 | 15/16 | pass |
| Stock | Codex + guides | 38927/258400 | 2,451,715 | 0 | 2,412,422 | 2,451,715 | 12,290 | 0 | 2,544 s | 33/33 | 13/16 | pass |
| Stock | V1 | 37372/258400 | 1,952,066 | 366,337 | 2,251,504 | 2,318,403 | 16,245 | 0 | 2,885 s | 33/33 | 15/16 | pass |
| Stock | V1.5 | 30881/258400 | 1,229,187 | 1,199,130 | 2,338,639 | 2,428,317 | 17,502 | 0 | 2,946 s | 33/33 | 14/16 | pass |
| Stock | Ryan | 34912/258400 | 1,777,641 | 310,119 | 2,029,263 | 2,087,760 | 14,462 | 0 | 2,521 s | 33/33 | 16/16 | pass |
| Stock | pstack | 31854/258400 | 1,483,493 | 941,626 | 2,299,761 | 2,425,119 | 22,644 | 0 | 2,910 s | 33/33 | 16/16 | pass |
| Stock | Dex | 31013/258400 | 1,473,851 | 209,887 | 1,619,393 | 1,683,738 | 14,801 | 0 | 2,216 s | 33/33 | 16/16 | pass |
| Sales | Plain Codex | 41997/258400 | 2,215,454 | 1,215,667 | 3,326,089 | 3,431,121 | 19,784 | 0 | 2,813 s | 31/31 | 12/17 | pass |
| Sales | Codex + guides | 49289/258400 | 3,202,494 | 731,341 | 3,853,843 | 3,933,835 | 17,629 | 0 | 2,675 s | 31/31 | 12/17 | pass |
| Sales | V1 | 46444/258400 | 3,120,620 | 503,422 | 3,551,713 | 3,624,042 | 16,340 | 0 | 2,156 s | 31/31 | 14/17 | pass |
| Sales | V1.5 | 38987/258400 | 2,357,783 | 710,272 | 2,999,060 | 3,068,055 | 16,601 | 0 | 2,362 s | 31/31 | 14/17 | pass |
| Sales | Ryan | 42315/258400 | 2,916,470 | 797,551 | 3,638,153 | 3,714,021 | 17,146 | 0 | 2,296 s | 31/31 | 11/17 | pass |
| Sales | pstack | 30031/258400 | 1,234,926 | 1,707,809 | 2,805,293 | 2,942,735 | 24,642 | 0 | 2,698 s | 31/31 | 17/17 | pass |
| Sales | Dex | 38256/258400 | 2,613,387 | 173,261 | 2,718,437 | 2,786,648 | 16,451 | 0 | 2,661 s | 31/31 | 11/17 | pass |
| Billing | Plain Codex | 33646/258400 | 1,282,468 | 1,031,735 | 2,198,444 | 2,314,203 | 20,622 | 0 | 2,024 s | 31/31 | 13/16 | pass |
| Billing | Codex + guides | 34549/258400 | 1,757,397 | 1,050,472 | 2,715,759 | 2,807,869 | 18,201 | 0 | 1,941 s | 31/31 | 13/16 | pass |
| Billing | V1 | 39256/258400 | 2,437,582 | 743,435 | 3,094,143 | 3,181,017 | 18,426 | 0 | 1,955 s | 31/31 | 13/16 | pass |
| Billing | V1.5 | 30601/258400 | 1,433,213 | 946,056 | 2,290,543 | 2,379,269 | 17,556 | 0 | 1,882 s | 31/31 | 13/16 | pass |
| Billing | Ryan | 46789/258400 | 3,517,323 | 462,941 | 3,906,569 | 3,980,264 | 15,867 | 0 | 1,792 s | 31/31 | 9/16 | pass |
| Billing | pstack | 35040/258400 | 1,410,476 | 1,595,391 | 2,850,433 | 3,005,867 | 26,062 | 0 | 1,915 s | 31/31 | 15/16 | pass |
| Billing | Dex | 34563/258400 | 1,441,405 | 1,414,777 | 2,678,240 | 2,856,182 | 29,671 | 0 | 2,054 s | 31/31 | 14/16 | pass |

Private checks cover the final submission. The defect count measures how many seeded faults the submitted tests caught. Neither count represents independent missions. Outcomes are automated grades. Saved notes alone do not establish evidence quality. Infrastructure incidents and pending launches remain in starts but outside valid outcomes. Unstarted slots have no score.
