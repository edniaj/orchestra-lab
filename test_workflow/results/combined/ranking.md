# Experiment 1 · Six workflows on matched tasks

All six methods have an unguided attempt for order edits with default compaction and for downloads with both compaction settings. Each task gets half the weight. Downloads averages its two settings first. The pass column counts all three attempts. There was one trial per setting. V1.5 ran later. Exclude reports and migration from this ranking because the set of workflows differs. [Wave 1](../wave1/ranking.md) · [V1.5 comparisons](../v1_5/report.md)

All runs had the shared task specification. Time has zero weight in scores and ties.

| Rank | Workflow | Score | Peak window | Team input | Time | Pass |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Codex | 100.0 | 7.19% | 367k | 4m 22s | 3/3 |
| 2 | V1.5 | 92.6 | 7.35% | 430k | 4m 24s | 3/3 |
| 3 | Ryan | 82.5 | 7.68% | 545k | 4m 35s | 3/3 |
| 4 | V1 | 81.9 | 7.77% | 543k | 4m 34s | 3/3 |
| 5 | Dex | 72.7 | 8.22% | 693k | 6m 07s | 3/3 |
| 6 | pstack | 71.3 | 7.89% | 821k | 5m 41s | 3/3 |

## How to read the score

Every required check must pass to receive an efficiency score. Each component is the best eligible measurement in this table divided by the row’s measurement. The score keeps the original 4 to 3 ratio between peak lead window use (4/7, about 57.14%) and team input (3/7, about 42.86%). A score of 100 matches both best values. Exact ties share a rank. Ranks use unrounded scores.

The weights reflect a preference for keeping the lead’s window small. They were chosen after the runs. This exploratory score measures efficiency at equal pass rates. It cannot establish context quality or reliability. Early compaction compresses differences in peak readings. Team input includes cached and repeated history. Time includes verification and can vary with concurrent load. Scores are relative to each table.

[Unrounded data](ranking.csv) · [Raw results](raw_results.csv) · [V1.5 raw results](../v1_5/raw_results.csv) · [Archived scores including time](../with_time/combined/ranking.md)
