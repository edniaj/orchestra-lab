# Archive · Wave 1 · Ten averages

**Original scoring with 30% weight on elapsed time.** [Current scores excluding time](../../wave1/averages.md)

Each row gives equal weight to the guided and unguided attempts for one compaction setting. [See individual runs](ranking.md).

Early ✓ requests compaction at 18,500 tokens. A dash uses the default setting. All runs had the shared task specification.

| Rank | Workflow | Early | Score | Peak window | Team input | Time | Pass |
| ---: | --- | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | V1 | ✓ | 99.3 | 7.10% | 536k | 5m 51s | 2/2 |
| 2 | Codex | ✓ | 95.7 | 7.09% | 533k | 6m 43s | 2/2 |
| 3 | Ryan | ✓ | 91.6 | 7.01% | 671k | 6m 19s | 2/2 |
| 4 | Dex | ✓ | 86.0 | 7.05% | 706k | 7m 25s | 2/2 |
| 5 | Ryan | — | 80.1 | 8.59% | 877k | 6m 00s | 2/2 |
| 6 | pstack | ✓ | 79.1 | 7.09% | 1,121k | 6m 56s | 2/2 |
| 7 | V1 | — | 70.4 | 10.29% | 962k | 6m 37s | 2/2 |
| 8 | Codex | — | 67.2 | 11.22% | 998k | 6m 41s | 2/2 |
| 9 | pstack | — | 66.2 | 9.97% | 1,153k | 7m 15s | 2/2 |
| 10 | Dex | — | 59.0 | 12.14% | 1,237k | 7m 37s | 2/2 |

## How to read the score

Every required check must pass to receive an efficiency score. Each component is the best eligible measurement in this table divided by the row’s measurement. The score is 40 times that ratio for peak window use, plus 30 times the ratio for team input and 30 times the ratio for elapsed time. A score of 100 would match the best observed value on all three. Scores use unrounded measurements.

The weights reflect a preference for keeping the lead’s window small. They were chosen after the runs. This exploratory score measures efficiency at equal pass rates. It cannot establish context quality or reliability. Early compaction compresses differences in peak readings. Team input includes cached and repeated history. Time includes verification and can vary with concurrent load. Scores are relative to each table.

[Unrounded data](averages.csv) · [Raw results](../../wave1/raw_results.csv)
