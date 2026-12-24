# Seven setups on Tryton and Django

**19 verified first attempts from 21 starts.** 21 of 21 planned slots have valid outcomes. Each setup had one slot per mission, medium reasoning and default automatic compaction. Only Codex + map received the application map. Comparing it with V1 changes both workflow and navigation. Time has zero weight. These three missions support descriptive comparisons only.

[Interactive comparison](index.html) · [Setup totals](arm_summary.csv) · [Mission pairs](paired.csv) · [Launches](raw_results.csv) · [Calls](usage_events.csv)

## First attempts

| Workflow | Starts | Valid | Mean lead peak | Team input | Uncached | Output | Helpers | Notes | Mean verified time | Private | Defects caught | Passes / starts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain Codex | 3 | 3 | 14.30% | 8,510,117 | 290,298 | 59,152 | 13 | 0 | 1,537 s | 95/95 | 33/49 | 3/3 |
| Codex + map | 3 | 3 | 14.39% | 8,985,122 | 217,297 | 51,061 | 8 | 0 | 1,573 s | 95/95 | 38/49 | 3/3 |
| V1 | 3 | 3 | 16.04% | 10,183,931 | 293,729 | 59,051 | 13 | 12 | 1,908 s | 95/95 | 41/49 | 3/3 |
| V1.5 | 3 | 3 | 15.28% | 8,627,470 | 231,334 | 49,762 | 8 | 0 | 1,543 s | 95/95 | 31/49 | 3/3 |
| Ryan | 3 | 3 | 17.07% | 11,235,880 | 255,604 | 54,135 | 8 | 0 | 1,570 s | 93/95 | 37/49 | 2/3 |
| pstack | 3 | 3 | 13.32% | 10,123,178 | 514,584 | 84,033 | 33 | 0 | 1,876 s | 93/95 | 42/49 | 2/3 |
| Dex | 3 | 3 | 14.33% | 8,034,166 | 332,016 | 60,784 | 15 | 0 | 1,440 s | 95/95 | 39/49 | 3/3 |

Work totals cover valid outcomes including failures. Team input sums lead and helper calls, counting repeated history and cached input once per call. The lead peak is the largest single lead input divided by that call’s reported capacity, averaged across missions. Dex includes both lead sessions when present. Verified time includes grading. Dashes indicate unavailable values.

## Same-mission differences

Subtract the reference from the workflow. Work differences are means over valid pairs. Delivery differences count passes across three missions. Brackets give worst and best possible differences with unresolved outcomes. Every incomplete comparison is inconclusive.

| Workflow | Reference | Valid pairs | Both passed | Lead peak Δ (tokens) | Team input Δ | Output Δ | Defects caught Δ | Pass Δ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Codex + map | Plain Codex | 3 | 3 | +222.7 | +158,335.0 | -2,697.0 | +1.7 | +0 |
| V1 | Plain Codex | 3 | 3 | +4,495.3 | +557,938.0 | -33.7 | +2.7 | +0 |
| V1.5 | Plain Codex | 3 | 3 | +2,542.7 | +39,117.7 | -3,130.0 | -0.7 | +0 |
| Ryan | Plain Codex | 3 | 2 | +7,155.3 | +908,587.7 | -1,672.3 | +1.3 | -1 |
| pstack | Plain Codex | 3 | 2 | -2,535.7 | +537,687.0 | +8,293.7 | +3.0 | -1 |
| Dex | Plain Codex | 3 | 3 | +89.0 | -158,650.3 | +544.0 | +2.0 | +0 |
| Codex + map | V1 | 3 | 3 | -4,272.7 | -399,603.0 | -2,663.3 | -1.0 | +0 |
| V1.5 | V1 | 3 | 3 | -1,952.7 | -518,820.3 | -3,096.3 | -3.3 | +0 |
| Ryan | V1 | 3 | 2 | +2,660.0 | +350,649.7 | -1,638.7 | -1.3 | -1 |
| pstack | V1 | 3 | 2 | -7,031.0 | -20,251.0 | +8,327.3 | +0.3 | -1 |
| Dex | V1 | 3 | 3 | -4,406.3 | -716,588.3 | +577.7 | -0.7 | +0 |

## All planned slots

| Mission | Workflow | Peak / capacity | Lead input | Helper input | Cached | Team input | Output | Compactions | Elapsed | Private | Defects caught | Outcome |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Stock | Plain Codex | 32492/258400 | 1,288,761 | 709,090 | 1,904,964 | 1,997,851 | 19,695 | 0 | 1,718 s | 33/33 | 16/16 | pass |
| Stock | Codex + map | 25043/258400 | 1,001,779 | 221,007 | 1,180,539 | 1,222,786 | 11,670 | 0 | 896 s | 33/33 | 14/16 | pass |
| Stock | V1 | 45547/258400 | 3,431,677 | 65,048 | 3,442,718 | 3,496,725 | 13,377 | 0 | 1,936 s | 33/33 | 12/16 | pass |
| Stock | V1.5 | 37158/258400 | 1,927,071 | 260,039 | 2,136,025 | 2,187,110 | 12,843 | 0 | 1,162 s | 33/33 | 15/16 | pass |
| Stock | Ryan | 46055/258400 | 3,080,215 | 390,082 | 3,388,088 | 3,470,297 | 17,708 | 0 | 1,350 s | 33/33 | 16/16 | pass |
| Stock | pstack | 24523/258400 | 823,352 | 1,205,406 | 1,875,335 | 2,028,758 | 26,383 | 0 | 1,634 s | 33/33 | 16/16 | pass |
| Stock | Dex | 33477/258400 | 1,434,786 | 806,365 | 2,128,191 | 2,241,151 | 20,628 | 0 | 1,218 s | 33/33 | 15/16 | pass |
| Sales | Plain Codex | 41983/258400 | 2,868,702 | 813,245 | 3,603,712 | 3,681,947 | 18,665 | 0 | 1,489 s | 31/31 | 9/17 | pass |
| Sales | Codex + map | 44595/258400 | 3,067,572 | 957,826 | 3,950,157 | 4,025,398 | 18,303 | 0 | 2,087 s | 31/31 | 11/17 | pass |
| Sales | V1 | 44203/258400 | 2,918,678 | 803,145 | 3,623,679 | 3,721,823 | 20,737 | 0 | 2,087 s | 31/31 | 15/17 | pass |
| Sales | V1.5 | 42663/258400 | 2,680,786 | 806,840 | 3,401,836 | 3,487,626 | 18,099 | 0 | 1,969 s | 31/31 | 9/17 | pass |
| Sales | Ryan | 44861/258400 | 3,213,637 | 793,072 | 3,928,565 | 4,006,709 | 18,485 | 0 | 1,790 s | 31/31 | 12/17 | pass |
| Sales | pstack | 39613/258400 | 1,989,861 | 2,288,351 | 4,110,559 | 4,278,212 | 27,526 | 0 | 2,118 s | 31/31 | 16/17 | pass |
| Sales | Dex | 35045/258400 | 2,031,422 | 353,915 | 2,303,704 | 2,385,337 | 15,898 | 0 | 1,357 s | 31/31 | 12/17 | pass |
| Billing | Plain Codex | 36379/258400 | 1,903,773 | 926,546 | 2,711,143 | 2,830,319 | 20,792 | 0 | 1,406 s | 31/31 | 8/16 | pass |
| Billing | Codex + map | 41884/258400 | 2,486,037 | 1,250,901 | 3,637,129 | 3,736,938 | 21,088 | 0 | 1,736 s | 31/31 | 13/16 | pass |
| Billing | V1 | 34590/258400 | 1,626,645 | 1,338,738 | 2,823,805 | 2,965,383 | 24,937 | 0 | 1,701 s | 31/31 | 14/16 | pass |
| Billing | V1.5 | 38661/258400 | 2,181,015 | 771,719 | 2,858,275 | 2,952,734 | 18,820 | 0 | 1,499 s | 31/31 | 7/16 | pass |
| Billing | Ryan | 41404/258400 | 2,493,637 | 1,265,237 | 3,663,623 | 3,758,874 | 17,942 | 0 | 1,520 s | 29/31 | 9/16 | fail |
| Billing | pstack | 39111/258400 | 1,894,124 | 1,922,084 | 3,622,700 | 3,816,208 | 30,124 | 0 | 1,660 s | 29/31 | 10/16 | fail |
| Billing | Dex | 42599/258400 | 2,309,838 | 1,097,840 | 3,270,255 | 3,407,678 | 24,258 | 0 | 1,744 s | 31/31 | 12/16 | pass |

Private checks cover the final submission. The defect count measures how many seeded faults the submitted tests caught. Neither count represents independent missions. Outcomes are automated grades. Saved notes alone do not establish evidence quality. Infrastructure incidents and pending launches remain in starts but outside valid outcomes. Unstarted slots have no score.
