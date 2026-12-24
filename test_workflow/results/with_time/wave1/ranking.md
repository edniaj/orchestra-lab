# Archive · Wave 1 · All 20 configurations

**Original scoring with 30% weight on elapsed time.** [Current scores excluding time](../../wave1/ranking.md)

The same interrupted CSV download, once per configuration. The mandatory handoff occurred in every run. [Compare ten averages](averages.md).

Guidance ✓ means the repository map and optional guides were available. A dash means no added map. Early ✓ requests compaction at 18,500 tokens. A dash uses the default setting. All runs had the shared task specification.

| Rank | Workflow | Guidance | Early | Score | Peak window | Team input | Time | Pass |
| ---: | --- | :---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Ryan | — | — | 94.3 | 6.80% | 580k | 4m 45s | 1/1 |
| 2 | Dex | ✓ | ✓ | 92.0 | 7.05% | 484k | 5m 52s | 1/1 |
| 3 | Codex | — | ✓ | 90.7 | 7.11% | 469k | 6m 22s | 1/1 |
| 4 | V1 | — | ✓ | 89.1 | 7.11% | 542k | 5m 44s | 1/1 |
| 5 | V1 | ✓ | ✓ | 88.8 | 7.09% | 530k | 5m 58s | 1/1 |
| 6 | Codex | — | — | 86.9 | 8.59% | 517k | 5m 05s | 1/1 |
| 7 | Ryan | — | ✓ | 84.6 | 7.09% | 588k | 6m 25s | 1/1 |
| 8 | Codex | ✓ | ✓ | 82.3 | 7.07% | 596k | 7m 04s | 1/1 |
| 9 | Ryan | ✓ | ✓ | 80.8 | 6.93% | 755k | 6m 13s | 1/1 |
| 10 | pstack | — | ✓ | 76.3 | 7.06% | 937k | 6m 16s | 1/1 |
| 11 | Dex | — | ✓ | 69.7 | 7.04% | 928k | 8m 59s | 1/1 |
| 12 | pstack | ✓ | ✓ | 67.7 | 7.13% | 1,306k | 7m 36s | 1/1 |
| 13 | pstack | ✓ | — | 65.4 | 8.85% | 1,084k | 6m 35s | 1/1 |
| 14 | V1 | ✓ | — | 65.0 | 9.79% | 915k | 6m 33s | 1/1 |
| 15 | V1 | — | — | 60.5 | 10.79% | 1,009k | 6m 41s | 1/1 |
| 16 | Dex | — | — | 58.5 | 10.82% | 1,031k | 7m 14s | 1/1 |
| 17 | Ryan | ✓ | — | 57.9 | 10.37% | 1,173k | 7m 14s | 1/1 |
| 18 | pstack | — | — | 54.1 | 11.10% | 1,222k | 7m 55s | 1/1 |
| 19 | Dex | ✓ | — | 47.8 | 13.46% | 1,442k | 8m 00s | 1/1 |
| 20 | Codex | ✓ | — | 46.4 | 13.85% | 1,478k | 8m 17s | 1/1 |

## How to read the score

Every required check must pass to receive an efficiency score. Each component is the best eligible measurement in this table divided by the row’s measurement. The score is 40 times that ratio for peak window use, plus 30 times the ratio for team input and 30 times the ratio for elapsed time. A score of 100 would match the best observed value on all three. Scores use unrounded measurements.

The weights reflect a preference for keeping the lead’s window small. They were chosen after the runs. This exploratory score measures efficiency at equal pass rates. It cannot establish context quality or reliability. Early compaction compresses differences in peak readings. Team input includes cached and repeated history. Time includes verification and can vary with concurrent load. Scores are relative to each table.

[Unrounded data](ranking.csv) · [Raw results](../../wave1/raw_results.csv)
