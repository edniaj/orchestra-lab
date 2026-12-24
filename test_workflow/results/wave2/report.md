# Scored Django attempts

15 launch records across 15 of 15 retained assignments. Each cell has one planned attempt. These observations cannot establish a ranking.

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
