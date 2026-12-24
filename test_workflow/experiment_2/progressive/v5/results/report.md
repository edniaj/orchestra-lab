# Seven setups on Tryton and Django

**21 verified first attempts from 21 starts.** 21 of 21 planned slots have valid outcomes. Each setup had one slot per mission, medium reasoning and default automatic compaction. Only plain Codex ran without the root and local maps. Use Codex + guides as the reference for workflows with identical navigation. Time has zero weight. These three missions support descriptive comparisons only.

[Interactive comparison](index.html) · [Setup totals](arm_summary.csv) · [Mission pairs](paired.csv) · [Launches](raw_results.csv) · [Calls](usage_events.csv)

## First attempts

| Workflow | Starts | Valid | Mean lead peak | Team input | Uncached | Output | Helpers | Notes | Mean verified time | Private | Defects caught | Passes / starts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain Codex | 3 | 3 | 13.93% | 9,180,289 | 335,792 | 69,606 | 16 | 0 | 1,501 s | 96/96 | 38/51 | 3/3 |
| Codex + guides | 3 | 3 | 12.56% | 7,503,772 | 232,193 | 54,962 | 10 | 0 | 1,226 s | 96/96 | 39/51 | 3/3 |
| V1 | 3 | 3 | 15.98% | 9,684,013 | 233,998 | 52,044 | 9 | 12 | 1,357 s | 96/96 | 45/51 | 3/3 |
| V1.5 | 3 | 3 | 14.07% | 7,296,538 | 247,483 | 55,072 | 12 | 0 | 1,413 s | 96/96 | 43/51 | 3/3 |
| Ryan | 3 | 3 | 16.73% | 10,501,979 | 264,804 | 55,781 | 9 | 0 | 1,478 s | 96/96 | 42/51 | 3/3 |
| pstack | 3 | 3 | 11.51% | 8,332,337 | 459,143 | 81,115 | 32 | 0 | 1,476 s | 96/96 | 48/51 | 3/3 |
| Dex | 3 | 3 | 12.88% | 7,829,997 | 384,163 | 73,156 | 21 | 0 | 1,662 s | 96/96 | 43/51 | 3/3 |

Work totals cover valid outcomes including failures. Team input sums lead and helper calls, counting repeated history and cached input once per call. The lead peak is the largest single lead input divided by that call’s reported capacity, averaged across missions. Dex includes both lead sessions when present. Verified time includes grading. Dashes indicate unavailable values.

## Same-mission differences

Subtract the reference from the workflow. Work differences are means over valid pairs. Delivery differences count passes across three missions. Brackets give worst and best possible differences with unresolved outcomes. Every incomplete comparison is inconclusive.

| Workflow | Reference | Valid pairs | Both passed | Lead peak Δ (tokens) | Team input Δ | Output Δ | Defects caught Δ | Pass Δ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Codex + guides | Plain Codex | 3 | 3 | -3,548.0 | -558,839.0 | -4,881.3 | +0.3 | +0 |
| V1 | Plain Codex | 3 | 3 | +5,286.3 | +167,908.0 | -5,854.0 | +2.3 | +0 |
| V1.5 | Plain Codex | 3 | 3 | +362.7 | -627,917.0 | -4,844.7 | +1.7 | +0 |
| Ryan | Plain Codex | 3 | 3 | +7,222.3 | +440,563.3 | -4,608.3 | +1.3 | +0 |
| pstack | Plain Codex | 3 | 3 | -6,253.7 | -282,650.7 | +3,836.3 | +3.3 | +0 |
| Dex | Plain Codex | 3 | 3 | -2,727.7 | -450,097.3 | +1,183.3 | +1.7 | +0 |
| Codex + guides | V1 | 3 | 3 | -8,834.3 | -726,747.0 | +972.7 | -2.0 | +0 |
| V1.5 | V1 | 3 | 3 | -4,923.7 | -795,825.0 | +1,009.3 | -0.7 | +0 |
| Ryan | V1 | 3 | 3 | +1,936.0 | +272,655.3 | +1,245.7 | -1.0 | +0 |
| pstack | V1 | 3 | 3 | -11,540.0 | -450,558.7 | +9,690.3 | +1.0 | +0 |
| Dex | V1 | 3 | 3 | -8,014.0 | -618,005.3 | +7,037.3 | -0.7 | +0 |
| V1 | Codex + guides | 3 | 3 | +8,834.3 | +726,747.0 | -972.7 | +2.0 | +0 |
| V1.5 | Codex + guides | 3 | 3 | +3,910.7 | -69,078.0 | +36.7 | +1.3 | +0 |
| Ryan | Codex + guides | 3 | 3 | +10,770.3 | +999,402.3 | +273.0 | +1.0 | +0 |
| pstack | Codex + guides | 3 | 3 | -2,705.7 | +276,188.3 | +8,717.7 | +3.0 | +0 |
| Dex | Codex + guides | 3 | 3 | +820.3 | +108,741.7 | +6,064.7 | +1.3 | +0 |

## All planned slots

| Mission | Workflow | Peak / capacity | Lead input | Helper input | Cached | Team input | Output | Compactions | Elapsed | Private | Defects caught | Outcome |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Cycle count | Plain Codex | 50334/258400 | 3,205,314 | 920,873 | 4,035,459 | 4,126,187 | 21,010 | 0 | 1,342 s | 32/32 | 11/17 | pass |
| Cycle count | Codex + guides | 27292/258400 | 976,545 | 1,124,945 | 2,001,573 | 2,101,490 | 22,843 | 0 | 1,525 s | 32/32 | 14/17 | pass |
| Cycle count | V1 | 38650/258400 | 1,909,930 | 1,463,953 | 3,249,036 | 3,373,883 | 25,004 | 0 | 1,916 s | 32/32 | 17/17 | pass |
| Cycle count | V1.5 | 40275/258400 | 2,015,222 | 734,068 | 2,659,376 | 2,749,290 | 19,073 | 0 | 1,595 s | 32/32 | 14/17 | pass |
| Cycle count | Ryan | 44100/258400 | 2,591,807 | 1,052,995 | 3,538,753 | 3,644,802 | 20,514 | 0 | 1,951 s | 32/32 | 14/17 | pass |
| Cycle count | pstack | 42958/258400 | 2,230,743 | 1,509,599 | 3,556,948 | 3,740,342 | 30,708 | 0 | 1,748 s | 32/32 | 16/17 | pass |
| Cycle count | Dex | 30985/258400 | 1,367,110 | 1,177,983 | 2,414,711 | 2,545,093 | 24,257 | 0 | 1,788 s | 32/32 | 15/17 | pass |
| Campaign | Plain Codex | 32662/258400 | 1,381,959 | 1,900,449 | 3,124,902 | 3,282,408 | 28,645 | 0 | 1,798 s | 32/32 | 12/17 | pass |
| Campaign | Codex + guides | 36759/258400 | 2,320,373 | 678,564 | 2,926,378 | 2,998,937 | 17,657 | 0 | 1,037 s | 32/32 | 14/17 | pass |
| Campaign | V1 | 44382/258400 | 3,365,851 | 165,681 | 3,475,379 | 3,531,532 | 13,727 | 0 | 916 s | 32/32 | 14/17 | pass |
| Campaign | V1.5 | 32416/258400 | 1,696,746 | 340,621 | 1,978,108 | 2,037,367 | 15,282 | 0 | 1,265 s | 32/32 | 14/17 | pass |
| Campaign | Ryan | 41826/258400 | 2,665,460 | 647,757 | 3,234,013 | 3,313,217 | 17,725 | 0 | 1,219 s | 32/32 | 15/17 | pass |
| Campaign | pstack | 28313/258400 | 982,467 | 1,281,767 | 2,142,614 | 2,264,234 | 22,887 | 0 | 1,396 s | 32/32 | 17/17 | pass |
| Campaign | Dex | 42521/258400 | 2,037,928 | 1,598,608 | 3,478,029 | 3,636,536 | 28,903 | 0 | 1,933 s | 32/32 | 13/17 | pass |
| Forecast | Plain Codex | 25001/258400 | 900,503 | 871,191 | 1,684,136 | 1,771,694 | 19,951 | 0 | 1,363 s | 32/32 | 15/17 | pass |
| Forecast | Codex + guides | 33302/258400 | 1,913,293 | 490,052 | 2,343,628 | 2,403,345 | 14,462 | 0 | 1,118 s | 32/32 | 11/17 | pass |
| Forecast | V1 | 40824/258400 | 2,585,341 | 193,257 | 2,725,600 | 2,778,598 | 13,313 | 0 | 1,240 s | 32/32 | 14/17 | pass |
| Forecast | V1.5 | 36394/258400 | 1,554,498 | 955,383 | 2,411,571 | 2,509,881 | 20,717 | 0 | 1,379 s | 32/32 | 15/17 | pass |
| Forecast | Ryan | 43738/258400 | 2,758,038 | 785,922 | 3,464,409 | 3,543,960 | 17,542 | 0 | 1,263 s | 32/32 | 13/17 | pass |
| Forecast | pstack | 17965/258400 | 575,323 | 1,752,438 | 2,173,632 | 2,327,761 | 27,520 | 0 | 1,284 s | 32/32 | 15/17 | pass |
| Forecast | Dex | 26308/258400 | 928,267 | 720,101 | 1,553,094 | 1,648,368 | 19,996 | 0 | 1,265 s | 32/32 | 15/17 | pass |

Private checks cover the final submission. The defect count measures how many seeded faults the submitted tests caught. Neither count represents independent missions. Outcomes are automated grades. Saved notes alone do not establish evidence quality. Infrastructure incidents and pending launches remain in starts but outside valid outcomes. Unstarted slots have no score.
