# Wave 1 · All 20 configurations

The same interrupted CSV download, once per configuration. The mandatory handoff occurred in every run. [Compare ten averages](averages.md).

Guidance ✓ means the repository map and optional guides were available. A dash means no added map. Early ✓ requests compaction at 18,500 tokens. A dash uses the default setting. All runs had the shared task specification. Time has zero weight in scores and ties.

| Rank | Workflow | Guidance | Early | Score | Peak window | Team input | Time | Pass |
| ---: | --- | :---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Codex | — | ✓ | 97.6 | 7.11% | 469k | 6m 22s | 1/1 |
| 2 | Dex | ✓ | ✓ | 96.8 | 7.05% | 484k | 5m 52s | 1/1 |
| 3 | V1 | ✓ | ✓ | 92.8 | 7.09% | 530k | 5m 58s | 1/1 |
| 4 | Ryan | — | — | 91.8 | 6.80% | 580k | 4m 45s | 1/1 |
| 5 | V1 | — | ✓ | 91.8 | 7.11% | 542k | 5m 44s | 1/1 |
| 6 | Ryan | — | ✓ | 89.1 | 7.09% | 588k | 6m 25s | 1/1 |
| 7 | Codex | ✓ | ✓ | 88.8 | 7.07% | 596k | 7m 04s | 1/1 |
| 8 | Codex | — | — | 84.1 | 8.59% | 517k | 5m 05s | 1/1 |
| 9 | Ryan | ✓ | ✓ | 82.7 | 6.93% | 755k | 6m 13s | 1/1 |
| 10 | Dex | — | ✓ | 76.9 | 7.04% | 928k | 8m 59s | 1/1 |
| 11 | pstack | — | ✓ | 76.6 | 7.06% | 937k | 6m 16s | 1/1 |
| 12 | pstack | ✓ | ✓ | 69.9 | 7.13% | 1,306k | 7m 36s | 1/1 |
| 13 | pstack | ✓ | — | 62.5 | 8.85% | 1,084k | 6m 35s | 1/1 |
| 14 | V1 | ✓ | — | 61.7 | 9.79% | 915k | 6m 33s | 1/1 |
| 15 | V1 | — | — | 56.0 | 10.79% | 1,009k | 6m 41s | 1/1 |
| 16 | Dex | — | — | 55.4 | 10.82% | 1,031k | 7m 14s | 1/1 |
| 17 | Ryan | ✓ | — | 54.6 | 10.37% | 1,173k | 7m 14s | 1/1 |
| 18 | pstack | — | — | 51.5 | 11.10% | 1,222k | 7m 55s | 1/1 |
| 19 | Dex | ✓ | — | 42.8 | 13.46% | 1,442k | 8m 00s | 1/1 |
| 20 | Codex | ✓ | — | 41.7 | 13.85% | 1,478k | 8m 17s | 1/1 |

## How to read the score

Every required check must pass to receive an efficiency score. Each component is the best eligible measurement in this table divided by the row’s measurement. The score keeps the original 4 to 3 ratio between peak lead window use (4/7, about 57.14%) and team input (3/7, about 42.86%). A score of 100 matches both best values. Exact ties share a rank. Ranks use unrounded scores.

The weights reflect a preference for keeping the lead’s window small. They were chosen after the runs. This exploratory score measures efficiency at equal pass rates. It cannot establish context quality or reliability. Early compaction compresses differences in peak readings. Team input includes cached and repeated history. Time includes verification and can vary with concurrent load. Scores are relative to each table.

[Unrounded data](ranking.csv) · [Raw results](raw_results.csv) · [Archived scores including time](../with_time/wave1/ranking.md)
