# Django delivery scorecard

The first table for each setting counts verified deliveries across all launches, including failures and budget stops. All other table measurements use the same missions for every method within a compaction setting. A mission needs ten unique attempts and thirteen valid comparisons. A dash means unavailable.

Main peak averages the largest lead request in each attempt, measured in input tokens. The percentage averages that request’s share of its reported capacity. Team input, output and completed compactions are means per attempt. Overlap counts attempts with at least two simultaneous helpers. Seconds average time to verification or failure under concurrent load. The CSV separates these durations for completed launches.

Differences subtract the named Codex control. Plain is Codex without Guidance. Guided is Codex with Guidance. Change subtracts the original setup from the guided setup. Beyond Codex subtracts Codex’s own change. Verified differences count additional successes on matched missions. Compare speed and usage at equal quality. One attempt per condition cannot establish a ranking.

[Full scorecard](scorecard.csv) · [All launches](raw_results.csv) · [Individual comparisons](comparisons.csv)

## Default compaction

The grader verified 10 of 10 launches. Matched missions · M4. No fact scores were recorded.

| Method | Repo | Main peak | Team input | Output | Seconds | Compactions | Overlap | Pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Codex | original | 22,206 (8.6%) | 517,492 | 9,881 | 304.6 | 0.0 | 0/1 | 1/1 |
| Our V1 | original | 27,887 (10.8%) | 1,008,736 | 12,877 | 401.5 | 0.0 | 0/1 | 1/1 |
| Ryan | original | 17,584 (6.8%) | 580,065 | 7,761 | 284.9 | 0.0 | 0/1 | 1/1 |
| pstack | original | 28,674 (11.1%) | 1,222,344 | 16,815 | 474.8 | 0.0 | 1/1 | 1/1 |
| Dex | original | 27,960 (10.8%) | 1,031,111 | 14,033 | 434.1 | 0.0 | 1/1 | 1/1 |
| Codex | guided | 35,799 (13.9%) | 1,478,324 | 15,112 | 497.4 | 0.0 | 0/1 | 1/1 |
| Our V1 | guided | 25,289 (9.8%) | 914,550 | 12,429 | 392.7 | 0.0 | 0/1 | 1/1 |
| Ryan | guided | 26,794 (10.4%) | 1,173,350 | 12,939 | 434.2 | 0.0 | 0/1 | 1/1 |
| pstack | guided | 22,857 (8.8%) | 1,084,162 | 14,556 | 395.0 | 0.0 | 1/1 | 1/1 |
| Dex | guided | 34,783 (13.5%) | 1,442,194 | 13,888 | 480.2 | 0.0 | 0/1 | 1/1 |

### Differences from Codex

| Method | Control | Main peak | Team input | Output | Seconds | Δ passes |
|---|---|---:|---:|---:|---:|---:|
| Our V1 · original | Plain | +5,681 | +491,244 | +2,996 | +96.9 | 0 |
| Ryan · original | Plain | -4,622 | +62,573 | -2,120 | -19.7 | 0 |
| pstack · original | Plain | +6,468 | +704,852 | +6,934 | +170.2 | 0 |
| Dex · original | Plain | +5,754 | +513,619 | +4,152 | +129.5 | 0 |
| Codex · guided | Plain | +13,593 | +960,832 | +5,231 | +192.8 | 0 |
| Our V1 · guided | Plain | +3,083 | +397,058 | +2,548 | +88.1 | 0 |
| Ryan · guided | Plain | +4,588 | +655,858 | +3,058 | +129.6 | 0 |
| pstack · guided | Plain | +651 | +566,670 | +4,675 | +90.4 | 0 |
| Dex · guided | Plain | +12,577 | +924,702 | +4,007 | +175.6 | 0 |
| Our V1 · guided | Guided | -10,510 | -563,774 | -2,683 | -104.7 | 0 |
| Ryan · guided | Guided | -9,005 | -304,974 | -2,173 | -63.2 | 0 |
| pstack · guided | Guided | -12,942 | -394,162 | -556 | -102.4 | 0 |
| Dex · guided | Guided | -1,016 | -36,130 | -1,224 | -17.2 | 0 |

### Effect of adding guidance

| Method | Effect | Main peak | Team input | Output | Seconds | Δ passes |
|---|---|---:|---:|---:|---:|---:|
| Codex | Change | +13,593 | +960,832 | +5,231 | +192.8 | 0 |
| Our V1 | Change | -2,598 | -94,186 | -448 | -8.8 | 0 |
| Ryan | Change | +9,210 | +593,285 | +5,178 | +149.2 | 0 |
| pstack | Change | -5,817 | -138,182 | -2,259 | -79.8 | 0 |
| Dex | Change | +6,823 | +411,083 | -145 | +46.1 | 0 |
| Our V1 | Beyond Codex | -16,191 | -1,055,018 | -5,679 | -201.6 | 0 |
| Ryan | Beyond Codex | -4,383 | -367,547 | -53 | -43.5 | 0 |
| pstack | Beyond Codex | -19,410 | -1,099,014 | -7,490 | -272.5 | 0 |
| Dex | Beyond Codex | -6,770 | -549,749 | -5,376 | -146.7 | 0 |

## Early compaction

The grader verified 10 of 10 launches. Matched missions · M4. No fact scores were recorded.

| Method | Repo | Main peak | Team input | Output | Seconds | Compactions | Overlap | Pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Codex | original | 18,366 (7.1%) | 469,352 | 10,899 | 381.5 | 1.0 | 0/1 | 1/1 |
| Our V1 | original | 18,379 (7.1%) | 542,407 | 9,179 | 343.6 | 1.0 | 0/1 | 1/1 |
| Ryan | original | 18,309 (7.1%) | 587,763 | 10,025 | 384.5 | 1.0 | 0/1 | 1/1 |
| pstack | original | 18,237 (7.1%) | 937,276 | 12,429 | 375.9 | 1.0 | 1/1 | 1/1 |
| Dex | original | 18,203 (7.0%) | 928,386 | 14,186 | 538.6 | 2.0 | 0/1 | 1/1 |
| Codex | guided | 18,262 (7.1%) | 595,772 | 11,256 | 424.3 | 1.0 | 0/1 | 1/1 |
| Our V1 | guided | 18,323 (7.1%) | 530,342 | 9,411 | 358.1 | 1.0 | 0/1 | 1/1 |
| Ryan | guided | 17,912 (6.9%) | 754,761 | 9,364 | 373.0 | 1.0 | 0/1 | 1/1 |
| pstack | guided | 18,425 (7.1%) | 1,305,556 | 14,605 | 456.1 | 1.0 | 1/1 | 1/1 |
| Dex | guided | 18,211 (7.0%) | 483,520 | 9,733 | 352.2 | 1.0 | 0/1 | 1/1 |

### Differences from Codex

| Method | Control | Main peak | Team input | Output | Seconds | Δ passes |
|---|---|---:|---:|---:|---:|---:|
| Our V1 · original | Plain | +13 | +73,055 | -1,720 | -37.9 | 0 |
| Ryan · original | Plain | -57 | +118,411 | -874 | +3.0 | 0 |
| pstack · original | Plain | -129 | +467,924 | +1,530 | -5.6 | 0 |
| Dex · original | Plain | -163 | +459,034 | +3,287 | +157.1 | 0 |
| Codex · guided | Plain | -104 | +126,420 | +357 | +42.8 | 0 |
| Our V1 · guided | Plain | -43 | +60,990 | -1,488 | -23.4 | 0 |
| Ryan · guided | Plain | -454 | +285,409 | -1,535 | -8.5 | 0 |
| pstack · guided | Plain | +59 | +836,204 | +3,706 | +74.6 | 0 |
| Dex · guided | Plain | -155 | +14,168 | -1,166 | -29.3 | 0 |
| Our V1 · guided | Guided | +61 | -65,430 | -1,845 | -66.2 | 0 |
| Ryan · guided | Guided | -350 | +158,989 | -1,892 | -51.3 | 0 |
| pstack · guided | Guided | +163 | +709,784 | +3,349 | +31.7 | 0 |
| Dex · guided | Guided | -51 | -112,252 | -1,523 | -72.1 | 0 |

### Effect of adding guidance

| Method | Effect | Main peak | Team input | Output | Seconds | Δ passes |
|---|---|---:|---:|---:|---:|---:|
| Codex | Change | -104 | +126,420 | +357 | +42.8 | 0 |
| Our V1 | Change | -56 | -12,065 | +232 | +14.5 | 0 |
| Ryan | Change | -397 | +166,998 | -661 | -11.5 | 0 |
| pstack | Change | +188 | +368,280 | +2,176 | +80.2 | 0 |
| Dex | Change | +8 | -444,866 | -4,453 | -186.4 | 0 |
| Our V1 | Beyond Codex | +48 | -138,485 | -125 | -28.3 | 0 |
| Ryan | Beyond Codex | -293 | +40,578 | -1,018 | -54.3 | 0 |
| pstack | Beyond Codex | +292 | +241,860 | +1,819 | +37.3 | 0 |
| Dex | Beyond Codex | +112 | -571,286 | -4,810 | -229.2 | 0 |
