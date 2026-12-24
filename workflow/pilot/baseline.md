# Five methods against direct Codex

[Matched cases](baseline-cases.csv) · [Summary data](baseline-summary.csv) · [Django study](django/README.md) · [Comparison rule](../decisions.md#benchmark-baseline)

Percentages compare each method with direct Codex on the same cases and settings. Negative means fewer tokens. Every table has its own baseline. The score counts first submissions that passed, except for the two ledger tables where it counts correct decisions and findings.

**Window used** estimates the main agent’s largest reported input in tokens. For several cases we show the median of those inputs and compare it with the Codex median. **Main input** adds up all of the main agent’s calls. **Helpers** counts every other worker, including the handoff writer where used. **Total input** adds main and helpers. Repeated history counts each time. **Compactions** shows main / whole team. Shared helpers count in full for each receiving team.

## Hardest case only

The combined [Django ticket](django/protocol.md) has four defects across form handling and database queries. One submission must repair all four. This is one attempt per method per condition. This ticket also appears in the three-task Django tables below.

### Default compaction

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 1/1 | 22,703 | 129,406 | 0 | 129,406 | 0 / 0 |
| Our V1 | 1/1 | 18,708 (-17.6%) | 50,123 (-61.3%) | 220,237 | 270,360 (+108.9%) | 0 / 0 |
| Ryan | 1/1 | 23,077 (+1.6%) | 228,256 (+76.4%) | 0 | 228,256 (+76.4%) | 0 / 0 |
| pstack | 1/1 | 16,828 (-25.9%) | 47,098 (-63.6%) | 220,237 | 267,335 (+106.6%) | 0 / 0 |
| Dex | 1/1 | 21,978 (-3.2%) | 137,824 (+6.5%) | 309,063 | 446,887 (+245.3%) | 0 / 0 |

### Early compaction at 18,500 tokens

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 1/1 | 18,147 | 142,377 | 0 | 142,377 | 1 / 1 |
| Our V1 | 1/1 | 17,502 (-3.6%) | 92,590 (-35.0%) | 333,461 | 426,051 (+199.2%) | 1 / 3 |
| Ryan | 1/1 | 17,860 (-1.6%) | 142,109 (-0.2%) | 0 | 142,109 (-0.2%) | 1 / 1 |
| pstack | 1/1 | 17,924 (-1.2%) | 48,476 (-66.0%) | 333,461 | 381,937 (+168.3%) | 0 / 2 |
| Dex | 1/1 | 17,607 (-3.0%) | 154,448 (+8.5%) | 413,737 | 568,185 (+299.1%) | 2 / 5 |

## All three Django tasks

The two individual tickets are reused in the combined test. Their checks are correlated. These numbers cannot establish an accuracy advantage in a new repository.

### Django with default compaction

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 3/3 | 18,424 | 305,415 | 0 | 305,415 | 0 / 0 |
| Our V1 | 3/3 | 18,708 (+1.5%) | 180,736 (-40.8%) | 604,617 | 785,353 (+157.1%) | 0 / 0 |
| Ryan | 3/3 | 20,721 (+12.5%) | 492,810 (+61.4%) | 0 | 492,810 (+61.4%) | 0 / 0 |
| pstack | 3/3 | 16,828 (-8.7%) | 139,899 (-54.2%) | 604,617 | 744,516 (+143.8%) | 0 / 0 |
| Dex | 3/3 | 20,528 (+11.4%) | 361,261 (+18.3%) | 849,289 | 1,210,550 (+296.4%) | 0 / 0 |

### Django with early compaction

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 3/3 | 18,002 | 315,595 | 0 | 315,595 | 2 / 2 |
| Our V1 | 3/3 | 17,979 (-0.1%) | 237,195 (-24.8%) | 690,424 | 927,619 (+193.9%) | 1 / 4 |
| Ryan | 3/3 | 17,860 (-0.8%) | 403,797 (+27.9%) | 0 | 403,797 (+27.9%) | 3 / 3 |
| pstack | 3/3 | 16,599 (-7.8%) | 142,187 (-54.9%) | 690,424 | 832,611 (+163.8%) | 0 / 3 |
| Dex | 3/3 | 17,607 (-2.2%) | 415,916 (+31.8%) | 884,240 | 1,300,156 (+312.0%) | 3 / 8 |

## Other matched experiments

The earlier harnesses have different prompts, task scopes and file tools. Keep these comparisons separate. Each role name refers to the implementation in that experiment.

### Current records under default settings

Only the [last three cohorts](default.md) include all five methods. The extra control with two reports and no method guidance is omitted. The first three cohorts lack Ryan and Dex.

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 30/30 | 18,283 | 266,669 | 0 | 266,669 | 0 / 0 |
| Our V1 | 30/30 | 18,671 (+2.1%) | 276,070 (+3.5%) | 172,967 | 449,037 (+68.4%) | 0 / 0 |
| Ryan | 30/30 | 18,511 (+1.2%) | 275,074 (+3.2%) | 0 | 275,074 (+3.2%) | 0 / 0 |
| pstack | 30/30 | 15,842 (-13.4%) | 306,958 (+15.1%) | 172,967 | 479,925 (+80.0%) | 0 / 0 |
| Dex | 30/30 | 18,770 (+2.7%) | 321,260 (+20.5%) | 456,601 | 777,861 (+191.7%) | 0 / 0 |

### Changing records under the 3,650-token trigger

The [original stress run](benchmark.md#research-scores) used a shorter base prompt and multiple turns. The trigger can hide pre-compression inputs from the usage samples.

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 54/54 | 2,873 | 83,256 | 0 | 83,256 | 3 / 3 |
| Our V1 | 54/54 | 2,972 (+3.4%) | 76,770 (-7.8%) | 16,186 | 92,956 (+11.7%) | 0 / 0 |
| Ryan | 54/54 | 3,007 (+4.7%) | 91,904 (+10.4%) | 0 | 91,904 (+10.4%) | 3 / 3 |
| pstack | 54/54 | 3,397 (+18.2%) | 93,540 (+12.4%) | 16,186 | 109,726 (+31.8%) | 0 / 0 |
| Dex | 54/54 | 3,117 (+8.5%) | 93,472 (+12.3%) | 16,186 | 109,658 (+31.7%) | 0 / 0 |

### Three individual business rules

The [coding tasks](benchmark.md#one-request-to-working-code) used a 3,650-token trigger. We count a task only if every hidden case passed.

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 3/3 | 603 | 5,747 | 0 | 5,747 | 0 / 0 |
| Our V1 | 3/3 | 986 (+63.5%) | 8,457 (+47.2%) | 3,714 | 12,171 (+111.8%) | 0 / 0 |
| Ryan | 3/3 | 812 (+34.7%) | 8,255 (+43.6%) | 0 | 8,255 (+43.6%) | 0 / 0 |
| pstack | 3/3 | 796 (+32.0%) | 8,059 (+40.2%) | 3,714 | 11,773 (+104.9%) | 0 / 0 |
| Dex | 3/3 | 1,230 (+104.0%) | 13,267 (+130.9%) | 3,714 | 16,981 (+195.5%) | 0 / 0 |

### Forecast tracker with two builders

The [initial tracker run](benchmark.md#one-request-through-two-parallel-builders) gave every lead two builders. No research scouts ran because of conflicting instructions. The separate scout run has no direct Codex or Ryan arm, so it has no five-way comparison.

| Method | Score | Window used | Main input | Helpers | Total input | Compactions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct Codex | 1/1 | 1,349 | 12,422 | 9,849 | 22,271 | 0 / 0 |
| Our V1 | 1/1 | 1,662 (+23.2%) | 14,829 (+19.4%) | 14,326 | 29,155 (+30.9%) | 0 / 0 |
| Ryan | 1/1 | 1,654 (+22.6%) | 16,983 (+36.7%) | 14,256 | 31,239 (+40.3%) | 0 / 0 |
| pstack | 1/1 | 1,600 (+18.6%) | 13,256 (+6.7%) | 9,712 | 22,968 (+3.1%) | 0 / 0 |
| Dex | 1/1 | 2,066 (+53.2%) | 22,171 (+78.5%) | 11,050 | 33,221 (+49.2%) | 0 / 0 |

## Reproduce the comparison

Run `node workflow/pilot/scorecard.mjs` from the project root. This replays existing evidence offline. It regenerates these tables and both CSVs. The case CSV contains each matched attempt once. Each percentage uses 100 × (method − Codex) / Codex. Comparisons against zero use an absolute difference instead. The summary compares summed inputs and median window readings, never averages of percentage changes.

A complete group requires the same five methods for each case. Missing methods, mixed model versions and mismatched settings cannot form a valid comparison. Failed scored submissions remain in the denominator. [Earlier setup failures](setup-attempts.json) happened before scored submissions and are excluded. The experiments test Research within fixed tasks and interfaces. They do not separately evaluate problem framing or planning.
