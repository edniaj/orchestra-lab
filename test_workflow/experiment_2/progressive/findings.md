# Progressive disclosure across six software missions

**All 42 first attempts passed.** Every setup passed 20 supplied examples and 191 hidden checks. The largest difference was in the tests the teams left behind. The pstack research setup caught 96 out of 100 deliberate regressions. Plain Codex caught 78.

[Sortable dashboard](scores.html) · [42 raw results](raw_results.csv) · [Aggregates](scores.csv) · [Map use](map_access.csv) · [Before and after](comparison/comparison.md) · [Review](review.csv) · [Study design](README.md)

## What I would choose

For a large investigation with independent work, start with the [pstack research instructions](../../research/pstack.md). Ask helpers to divide the sources, bring back short findings and point to the evidence. The lead checks for gaps and resolves conflicting reports. Keep the existing implementation and verification requirements. This experiment used a shared Codex runner, so the result applies to that combination. No full external pstack system ran here.

There is a tradeoff. V1.5 used 44% less uncached input than pstack and 22 helpers instead of 64. Dex used the fewest total input tokens. Both caught 84 deliberate regressions. If helper use or uncached work matters more, V1.5 is a reasonable alternative. Cost in money was outside the measurement.

## Results by research setup

The efficiency score weights average peak context by 4/7 and total team input by 3/7. Only setups that passed every selected mission qualify. The [formula](README.md#interpretation) excludes time, output and test coverage. The peak column averages the largest lead call in each mission. The two Dex lead sessions contribute the larger peak. A lower number is better for peak and input.

| Rank | Setup | Maps | Efficiency | Mean peak tokens | Total input | Uncached input | Output | Helpers | Bugs caught | Pass |
| ---: | --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | pstack | ✓ | 96.02 | 31,027 | 16,706,058 | 877,377 | 154,463 | 64 | 96/100 | 6/6 |
| 2 | Dex | ✓ | 95.09 | 33,941 | 15,156,565 | 694,661 | 134,079 | 36 | 84/100 | 6/6 |
| 3 | V1.5 | ✓ | 93.58 | 34,926 | 15,172,179 | 494,882 | 106,731 | 22 | 84/100 | 6/6 |
| 4 | Plain Codex | — | 87.32 | 36,450 | 16,791,947 | 633,137 | 126,379 | 30 | 78/100 | 6/6 |
| 5 | Codex + guides | ✓ | 87.23 | 36,686 | 16,697,191 | 443,588 | 103,082 | 16 | 77/100 | 6/6 |
| 6 | V1 | ✓ | 77.62 | 41,155 | 18,807,475 | 460,100 | 103,055 | 18 | 87/100 | 6/6 |
| 7 | Ryan | ✓ | 73.96 | 42,280 | 20,284,024 | 472,864 | 103,256 | 15 | 78/100 | 6/6 |

Total input includes the cached history processed on every call. Uncached input is a subset. pstack's helpers used 8.79M of its 16.71M input tokens. Its lead averaged a 14.9% smaller peak than plain Codex while the full team used only 0.5% less input and 38.6% more uncached input. Parallel work kept the lead's window small here, with substantial work in other sessions.

## What the teams' tests caught

The grader introduced one fault at a time into separate copies. A detection needed a failing assertion in a test that passed both correct implementations. Import errors did not earn credit. A missed fault shows a gap in future protection. All submitted implementations passed the acceptance checks.

| Setup | Stock /16 | Sales /17 | Billing /16 | Cycle count /17 | Campaign /17 | Forecast /17 | Total /100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pstack | 16 | 17 | 15 | 16 | 17 | 15 | 96 |
| Dex | 16 | 11 | 14 | 15 | 13 | 15 | 84 |
| V1.5 | 14 | 14 | 13 | 14 | 14 | 15 | 84 |
| Plain Codex | 15 | 12 | 13 | 11 | 12 | 15 | 78 |
| Codex + guides | 13 | 12 | 13 | 14 | 14 | 11 | 77 |
| V1 | 15 | 14 | 13 | 17 | 14 | 14 | 87 |
| Ryan | 16 | 11 | 9 | 14 | 15 | 13 | 78 |

Every setup missed two specific faults. One let a price correction change a cost that was already invoiced. The other allowed malformed records through the forecast reader. pstack also missed the equivalent validation defect in cycle counting and a forecast piece number that accepted a Boolean as an integer. The [first 343](v4/results/mutants.csv) and [next 357](v5/results/mutants.csv) replays retain the individual outcomes. Across all 42 submissions, 704 of 785 passing test identifiers worked on both correct implementations.

## What the maps changed

- **Navigation alone.** Codex with guides used 0.6% less total input and 29.9% less uncached input than plain Codex. The mean peak was 0.6% higher. They tied at 6/6 deliveries with 77 versus 78 planted bugs caught. This small sample gives no clear evidence that maps alone improve success or shrink the lead's window.
- **Research with equal navigation.** Against Codex with guides, pstack used 0.1% more total input and 97.8% more uncached input, averaged a 15.4% smaller peak, and caught 19 more bugs. The shared directory maps were available to both.
- **Actual use.** All 36 guided teams opened at least one local map. The 6 controls received no added maps. Of 169 direct map reads, leads made 35 and helpers made 134. All 1,337 final hidden-check records matched a source the team had opened by the final request. A read alone does not prove understanding or show that the map led to it.
- **Earlier study.** On the only three tasks with a comparable earlier run, the six guided setups rose from 16/18 to 18/18 passes. Plain Codex, repeated unchanged, improved from 33 to 40 planted bugs caught. Repetition itself introduces variation. The second three tasks have no completed earlier comparison.

## How far to trust this

There was one attempt per setup per mission on related Tryton and Django tasks. A [sensitivity check](sensitivity.csv) reran the existing scoring formula on the recorded observations, leaving out one mission at a time. pstack led three of those six subsets, Dex two and V1.5 one. Treat the efficiency ranking as descriptive. All seven solved all six missions, so this study cannot show that any setup delivers more often.

The maximum lead input was 50,334 of 258,400 tokens (19.5%). All 42 runs used default compaction and none compacted automatically. The planned Dex transfer to a fresh lead was separate. We measured moderate context use, leaving early compaction and recovery under pressure unresolved.

Two masked reviewers independently checked each submission. Both saw behavioral tests and adequate handoffs in all 42. They agreed that 39 reports lacked attribution to the closing document and disagreed over whether a heading was sufficient in three. Both flagged an overstatement of rollback coverage in Ryan's forecast report. Its test checks rejection followed by a valid retry, without proving that earlier writes in the same delivery would be undone. These observations had no effect on automated grades.

## Audit trail

[Stock through billing](v4/results/index.html) · [Cycle count through forecast](v5/results/index.html) · [First receipt](v4/results/receipt.json) · [Second receipt](v5/results/receipt.json) · [First archive](v4/results/evidence.zip) · [Second archive](v5/results/evidence.zip)

The two audited groups contain 168 requests, 249 isolated sessions, 201 helper assignments, 9,803 model calls and 1,815 archived files. All 700 seeded replays completed. The [interrupted earlier expansion](../workflow_v5/retired/interrupted.json) and [startup incident](README.md#grader-startup-incident) are retained separately and excluded. No graded failure was retried. No early-compaction attempt or external architecture was added to this schedule.
