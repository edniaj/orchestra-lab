# Wave 1 · Ten averages

Each row gives equal weight to the guided and unguided attempts for one compaction setting. [See individual runs](ranking.md).

Early ✓ requests compaction at 18,500 tokens. A dash uses the default setting. All runs had the shared task specification. Time has zero weight in scores and ties.

| Rank | Workflow | Early | Score | Peak window | Team input | Time | Pass |
| ---: | --- | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Codex | ✓ | 99.4 | 7.09% | 533k | 6m 43s | 2/2 |
| 2 | V1 | ✓ | 98.9 | 7.10% | 536k | 5m 51s | 2/2 |
| 3 | Ryan | ✓ | 91.1 | 7.01% | 671k | 6m 19s | 2/2 |
| 4 | Dex | ✓ | 89.2 | 7.05% | 706k | 7m 25s | 2/2 |
| 5 | pstack | ✓ | 76.8 | 7.09% | 1,121k | 6m 56s | 2/2 |
| 6 | Ryan | — | 72.7 | 8.59% | 877k | 6m 00s | 2/2 |
| 7 | V1 | — | 62.7 | 10.29% | 962k | 6m 37s | 2/2 |
| 8 | pstack | — | 60.0 | 9.97% | 1,153k | 7m 15s | 2/2 |
| 9 | Codex | — | 58.6 | 11.22% | 998k | 6m 41s | 2/2 |
| 10 | Dex | — | 51.4 | 12.14% | 1,237k | 7m 37s | 2/2 |

## How to read the score

Every required check must pass to receive an efficiency score. Each component is the best eligible measurement in this table divided by the row’s measurement. The score keeps the original 4 to 3 ratio between peak lead window use (4/7, about 57.14%) and team input (3/7, about 42.86%). A score of 100 matches both best values. Exact ties share a rank. Ranks use unrounded scores.

The weights reflect a preference for keeping the lead’s window small. They were chosen after the runs. This exploratory score measures efficiency at equal pass rates. It cannot establish context quality or reliability. Early compaction compresses differences in peak readings. Team input includes cached and repeated history. Time includes verification and can vary with concurrent load. Scores are relative to each table.

[Unrounded data](averages.csv) · [Raw results](raw_results.csv) · [Archived scores including time](../with_time/wave1/averages.md)
