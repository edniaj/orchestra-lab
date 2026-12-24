# Scored Django attempts

35 launch records across 35 of 35 retained assignments. Each cell has one planned attempt. These observations cannot establish a ranking.

Every participant received the same explicit specification for their ticket. Plain means Codex without an added repository map. Guided means Codex with the map. Each Δ shows the attempt minus its matched control in **main peak tokens / team input tokens / wall seconds**.

Wall time runs from ticket release through independent verification or failure. Concurrent launches can compete for resources. Compare time only at equal quality and treat it as observed under load. Caps count as failures. † marks records with incomplete or confounded evidence. Their measurements are provisional and excluded from pairs. A dash indicates an unavailable or inapplicable measurement.

P/F/S counts final checks passed, failed and skipped. Design/test records a saved design and a regression flag. Automated checks leave design quality, test relevance, factual support and recovery after handoff open for blinded review.

Peaks show the largest reported request divided by that worker’s reported capacity. Tokens show main + helpers = team, including replacement leads under main. Compactions count completed events as main + helpers. Helpers show launches / peak concurrent.

The [raw results](raw_results.csv) use evidence paths relative to the input batch. The [matched differences](comparisons.csv) use milliseconds and numeric pass flags.

At the owner's request Wave 2 was reduced from 60 to 15 after seven assignments had started. Forty-five unlaunched assignments were removed. Four Windows checkout failures before ticket release are preserved separately. The retained trials do not cover every combination.

## M1 · default compaction

The runner marked 5/5 launches verified. 0 launches have evidence flags. 4/4 plain and 0/0 guided comparisons available.

| Assignment | Repo | Checks P/F/S | Design/test | Wall s | Δ vs plain | Δ vs guided | Outcome |
|---|---|---|---|---:|---:|---:|---|
| B01-codex | original | 19/0/0 | yes/yes | 180.5 | — | — | verified |
| B01-v1 | original | 19/0/0 | yes/yes | 176.3 | +129 / +68,998 / -4.2 | — | verified |
| B01-ryan | original | 19/0/0 | yes/yes | 215.5 | +4,835 / +263,936 / +35.0 | — | verified |
| B01-pstack | original | 19/0/0 | yes/yes | 255.9 | +408 / +319,760 / +75.4 | — | verified |
| B01-dex | original | 21/0/0 | yes/yes | 247.8 | +2,508 / +164,174 / +67.3 | — | verified |

| Assignment | Main peak | Helper peak | Input | Output | Compactions | Handoffs | Helpers |
|---|---:|---:|---:|---:|---:|---:|---:|
| B01-codex | 16,895/258,400 (6.5%) | — | 241,461 + 0 = 241,461 | 5,011 + 0 = 5,011 | 0 + 0 | 0 | 0/0 |
| B01-v1 | 17,024/258,400 (6.6%) | — | 310,459 + 0 = 310,459 | 5,044 + 0 = 5,044 | 0 + 0 | 0 | 0/0 |
| B01-ryan | 21,730/258,400 (8.4%) | — | 505,397 + 0 = 505,397 | 5,577 + 0 = 5,577 | 0 + 0 | 0 | 0/0 |
| B01-pstack | 17,303/258,400 (6.7%) | 9,906/258,400 (3.8%) | 273,177 + 288,044 = 561,221 | 5,275 + 3,763 = 9,038 | 0 + 0 | 0 | 3/3 |
| B01-dex | 19,403/258,400 (7.5%) | — | 405,635 + 0 = 405,635 | 6,965 + 0 = 6,965 | 0 + 0 | 1 | 0/0 |


## M2 · early compaction

The runner marked 3/3 launches verified. 0 launches have evidence flags. 2/2 plain and 1/1 guided comparisons available.

| Assignment | Repo | Checks P/F/S | Design/test | Wall s | Δ vs plain | Δ vs guided | Outcome |
|---|---|---|---|---:|---:|---:|---|
| B14-codex | original | 17/0/0 | yes/yes | 327.7 | — | — | verified |
| B02-codex | guided | 19/0/0 | yes/yes | 432.9 | +515 / +295,327 / +105.2 | — | verified |
| B02-v1 | guided | 18/0/0 | yes/yes | 471.2 | +709 / +421,588 / +143.5 | +194 / +126,261 / +38.3 | verified |

| Assignment | Main peak | Helper peak | Input | Output | Compactions | Handoffs | Helpers |
|---|---:|---:|---:|---:|---:|---:|---:|
| B14-codex | 17,727/258,400 (6.9%) | — | 365,131 + 0 = 365,131 | 9,186 + 0 = 9,186 | 1 + 0 | 0 | 0/0 |
| B02-codex | 18,242/258,400 (7.1%) | — | 660,458 + 0 = 660,458 | 11,109 + 0 = 11,109 | 2 + 0 | 0 | 0/0 |
| B02-v1 | 18,436/258,400 (7.1%) | — | 786,719 + 0 = 786,719 | 12,552 + 0 = 12,552 | 2 + 0 | 0 | 0/0 |


## M3 · default compaction

The runner marked 4/4 launches verified. 0 launches have evidence flags. 3/3 plain and 2/2 guided comparisons available.

| Assignment | Repo | Checks P/F/S | Design/test | Wall s | Δ vs plain | Δ vs guided | Outcome |
|---|---|---|---|---:|---:|---:|---|
| B15-codex | original | 14/0/0 | yes/yes | 182.2 | — | — | verified |
| B03-codex | guided | 14/0/0 | yes/yes | 173.7 | +175 / -36,005 / -8.5 | — | verified |
| B03-ryan | guided | 14/0/0 | yes/yes | 175.7 | +404 / +45,929 / -6.5 | +229 / +81,934 / +2.0 | verified |
| B03-pstack | guided | 14/0/0 | yes/yes | 318.2 | -594 / +1,022,456 / +136.0 | -769 / +1,058,461 / +144.5 | verified |

| Assignment | Main peak | Helper peak | Input | Output | Compactions | Handoffs | Helpers |
|---|---:|---:|---:|---:|---:|---:|---:|
| B15-codex | 17,668/258,400 (6.8%) | — | 296,486 + 0 = 296,486 | 5,433 + 0 = 5,433 | 0 + 0 | 0 | 0/0 |
| B03-codex | 17,843/258,400 (6.9%) | — | 260,481 + 0 = 260,481 | 4,853 + 0 = 4,853 | 0 + 0 | 0 | 0/0 |
| B03-ryan | 18,072/258,400 (7.0%) | — | 342,415 + 0 = 342,415 | 4,717 + 0 = 4,717 | 0 + 0 | 0 | 0/0 |
| B03-pstack | 17,074/258,400 (6.6%) | 19,498/258,400 (7.5%) | 375,833 + 943,109 = 1,318,942 | 6,050 + 6,643 = 12,693 | 0 + 0 | 0 | 3/3 |


## M3 · early compaction

The runner marked 3/3 launches verified. 0 launches have evidence flags. 2/2 plain and 0/0 guided comparisons available.

| Assignment | Repo | Checks P/F/S | Design/test | Wall s | Δ vs plain | Δ vs guided | Outcome |
|---|---|---|---|---:|---:|---:|---|
| B07-codex | original | 13/0/0 | yes/yes | 203.1 | — | — | verified |
| B07-pstack | original | 14/0/0 | yes/yes | 276.5 | -2,426 / +583,455 / +73.4 | — | verified |
| B07-dex | original | 14/0/0 | yes/yes | 238.0 | -1,327 / +53,244 / +34.9 | — | verified |

| Assignment | Main peak | Helper peak | Input | Output | Compactions | Handoffs | Helpers |
|---|---:|---:|---:|---:|---:|---:|---:|
| B07-codex | 18,437/258,400 (7.1%) | — | 340,361 + 0 = 340,361 | 5,385 + 0 = 5,385 | 0 + 0 | 0 | 0/0 |
| B07-pstack | 16,011/258,400 (6.2%) | 14,457/258,400 (5.6%) | 314,372 + 609,444 = 923,816 | 5,698 + 5,401 = 11,099 | 0 + 0 | 0 | 3/3 |
| B07-dex | 17,110/258,400 (6.6%) | — | 393,605 + 0 = 393,605 | 6,047 + 0 = 6,047 | 0 + 0 | 1 | 0/0 |


## M4 · default compaction

The runner marked 10/10 launches verified. 0 launches have evidence flags. 9/9 plain and 4/4 guided comparisons available.

| Assignment | Repo | Checks P/F/S | Design/test | Wall s | Δ vs plain | Δ vs guided | Outcome |
|---|---|---|---|---:|---:|---:|---|
| B08-codex | original | 19/0/0 | yes/yes | 304.6 | — | — | verified |
| B08-v1 | original | 20/0/0 | yes/yes | 401.5 | +5,681 / +491,244 / +96.9 | — | verified |
| B08-ryan | original | 19/0/0 | yes/yes | 284.9 | -4,622 / +62,573 / -19.7 | — | verified |
| B08-pstack | original | 18/0/0 | yes/yes | 474.8 | +6,468 / +704,852 / +170.2 | — | verified |
| B08-dex | original | 19/0/0 | yes/yes | 434.1 | +5,754 / +513,619 / +129.5 | — | verified |
| B12-codex | guided | 20/0/0 | yes/yes | 497.4 | +13,593 / +960,832 / +192.8 | — | verified |
| B12-v1 | guided | 17/0/0 | yes/yes | 392.7 | +3,083 / +397,058 / +88.1 | -10,510 / -563,774 / -104.7 | verified |
| B12-ryan | guided | 18/0/0 | yes/yes | 434.2 | +4,588 / +655,858 / +129.6 | -9,005 / -304,974 / -63.2 | verified |
| B12-pstack | guided | 19/0/0 | yes/yes | 395.0 | +651 / +566,670 / +90.4 | -12,942 / -394,162 / -102.4 | verified |
| B12-dex | guided | 18/0/0 | yes/yes | 480.2 | +12,577 / +924,702 / +175.6 | -1,016 / -36,130 / -17.2 | verified |

| Assignment | Main peak | Helper peak | Input | Output | Compactions | Handoffs | Helpers |
|---|---:|---:|---:|---:|---:|---:|---:|
| B08-codex | 22,206/258,400 (8.6%) | — | 517,492 + 0 = 517,492 | 9,881 + 0 = 9,881 | 0 + 0 | 1 | 0/0 |
| B08-v1 | 27,887/258,400 (10.8%) | — | 1,008,736 + 0 = 1,008,736 | 12,877 + 0 = 12,877 | 0 + 0 | 1 | 0/0 |
| B08-ryan | 17,584/258,400 (6.8%) | — | 580,065 + 0 = 580,065 | 7,761 + 0 = 7,761 | 0 + 0 | 1 | 0/0 |
| B08-pstack | 28,674/258,400 (11.1%) | 11,788/258,400 (4.6%) | 872,347 + 349,997 = 1,222,344 | 13,457 + 3,358 = 16,815 | 0 + 0 | 1 | 3/3 |
| B08-dex | 27,960/258,400 (10.8%) | 8,838/258,400 (3.4%) | 885,505 + 145,606 = 1,031,111 | 11,941 + 2,092 = 14,033 | 0 + 0 | 1 | 2/2 |
| B12-codex | 35,799/258,400 (13.9%) | — | 1,478,324 + 0 = 1,478,324 | 15,112 + 0 = 15,112 | 0 + 0 | 1 | 0/0 |
| B12-v1 | 25,289/258,400 (9.8%) | — | 914,550 + 0 = 914,550 | 12,429 + 0 = 12,429 | 0 + 0 | 1 | 0/0 |
| B12-ryan | 26,794/258,400 (10.4%) | — | 1,173,350 + 0 = 1,173,350 | 12,939 + 0 = 12,939 | 0 + 0 | 1 | 0/0 |
| B12-pstack | 22,857/258,400 (8.8%) | 13,914/258,400 (5.4%) | 559,982 + 524,180 = 1,084,162 | 10,517 + 4,039 = 14,556 | 0 + 0 | 1 | 3/3 |
| B12-dex | 34,783/258,400 (13.5%) | — | 1,442,194 + 0 = 1,442,194 | 13,888 + 0 = 13,888 | 0 + 0 | 1 | 0/0 |


## M4 · early compaction

The runner marked 10/10 launches verified. 0 launches have evidence flags. 9/9 plain and 4/4 guided comparisons available.

| Assignment | Repo | Checks P/F/S | Design/test | Wall s | Δ vs plain | Δ vs guided | Outcome |
|---|---|---|---|---:|---:|---:|---|
| B04-codex | original | 21/0/0 | yes/yes | 381.5 | — | — | verified |
| B04-v1 | original | 19/0/0 | yes/yes | 343.6 | +13 / +73,055 / -37.9 | — | verified |
| B04-ryan | original | 19/0/0 | yes/yes | 384.5 | -57 / +118,411 / +3.0 | — | verified |
| B04-pstack | original | 18/0/0 | yes/yes | 375.9 | -129 / +467,924 / -5.6 | — | verified |
| B04-dex | original | 18/0/0 | yes/yes | 538.6 | -163 / +459,034 / +157.1 | — | verified |
| B16-codex | guided | 19/0/0 | yes/yes | 424.3 | -104 / +126,420 / +42.8 | — | verified |
| B16-v1 | guided | 18/0/0 | yes/yes | 358.1 | -43 / +60,990 / -23.4 | +61 / -65,430 / -66.2 | verified |
| B16-ryan | guided | 17/0/0 | yes/yes | 373.0 | -454 / +285,409 / -8.5 | -350 / +158,989 / -51.3 | verified |
| B16-pstack | guided | 20/0/0 | yes/yes | 456.1 | +59 / +836,204 / +74.6 | +163 / +709,784 / +31.7 | verified |
| B16-dex | guided | 17/0/0 | yes/yes | 352.2 | -155 / +14,168 / -29.3 | -51 / -112,252 / -72.1 | verified |

| Assignment | Main peak | Helper peak | Input | Output | Compactions | Handoffs | Helpers |
|---|---:|---:|---:|---:|---:|---:|---:|
| B04-codex | 18,366/258,400 (7.1%) | — | 469,352 + 0 = 469,352 | 10,899 + 0 = 10,899 | 1 + 0 | 1 | 0/0 |
| B04-v1 | 18,379/258,400 (7.1%) | — | 542,407 + 0 = 542,407 | 9,179 + 0 = 9,179 | 1 + 0 | 1 | 0/0 |
| B04-ryan | 18,309/258,400 (7.1%) | — | 587,763 + 0 = 587,763 | 10,025 + 0 = 10,025 | 1 + 0 | 1 | 0/0 |
| B04-pstack | 18,237/258,400 (7.1%) | 12,833/258,400 (5.0%) | 498,993 + 438,283 = 937,276 | 8,285 + 4,144 = 12,429 | 1 + 0 | 1 | 3/3 |
| B04-dex | 18,203/258,400 (7.0%) | — | 928,386 + 0 = 928,386 | 14,186 + 0 = 14,186 | 2 + 0 | 1 | 0/0 |
| B16-codex | 18,262/258,400 (7.1%) | — | 595,772 + 0 = 595,772 | 11,256 + 0 = 11,256 | 1 + 0 | 1 | 0/0 |
| B16-v1 | 18,323/258,400 (7.1%) | — | 530,342 + 0 = 530,342 | 9,411 + 0 = 9,411 | 1 + 0 | 1 | 0/0 |
| B16-ryan | 17,912/258,400 (6.9%) | — | 754,761 + 0 = 754,761 | 9,364 + 0 = 9,364 | 1 + 0 | 1 | 0/0 |
| B16-pstack | 18,425/258,400 (7.1%) | 16,859/258,400 (6.5%) | 632,628 + 672,928 = 1,305,556 | 9,620 + 4,985 = 14,605 | 1 + 0 | 1 | 3/3 |
| B16-dex | 18,211/258,400 (7.0%) | — | 483,520 + 0 = 483,520 | 9,733 + 0 = 9,733 | 1 + 0 | 1 | 0/0 |
