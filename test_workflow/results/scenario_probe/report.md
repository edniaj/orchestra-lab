# Experiment 1 · Wave 2 with an empty scenario

**0/6 passed.** Only the new plain Codex runs saw an empty `SCENARIO.md`. The file remained listed and the original instruction still asked the agent to read it. The owner request, delivery requirements, starter, tools and grader stayed the same. Removing the specification also removes product requirements. These later single attempts cannot establish causality.

## Direct comparisons with plain Codex

Changes are relative to the full specification with the same compaction setting. A negative change means less usage. The earlier study omitted M1 early and M2 default. Dashes mark missing controls. Public and hidden counts cover the fixed tests. The final verdict also requires a design and passing regression.

| Task | Early | Peak | Δ peak | Team input | Δ input | Compactions | Time | Public | Hidden | Pass |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Order edits | — | 15,429 | -8.7% | 239,276 | -0.9% | 0 | 2m 55s | 4/4 | 9/10 | ✗ |
| Order edits | ✓ | 15,177 | — | 250,547 | — | 0 | 2m 56s | 4/4 | 9/10 | ✗ |
| Sales reports | — | 24,101 | — | 651,657 | — | 0 | 5m 26s | 5/5 | 4/6 | ✗ |
| Sales reports | ✓ | 17,756 | +0.2% | 421,511 | +15.4% | 1 | 5m 46s | 5/5 | 4/6 | ✗ |
| Schema migration | — | 20,312 | +15.0% | 349,175 | +17.8% | 0 | 5m 03s | 2/2 | 3/6 | ✗ |
| Schema migration | ✓ | 16,905 | -8.3% | 383,536 | +12.7% | 1 | 7m 32s | 2/2 | 3/6 | ✗ |

[Raw rows](raw_results.csv) · [Paired data](comparisons.csv) · [Audit](audit.csv) · [Checks](checks.csv) · [Timing](timing.csv)

## Illustrative replacement rankings

**Asymmetric inputs.** The original plain Codex rows are replaced only in these views. Every other workflow still had the full specification. Guidance ✓ means an extra map and guides. Early ✓ requests compaction at 18,500 tokens. Team input includes cached and repeated history. Each score uses the best passing values in that table divided by the row’s values, weighted 4/7 for peak lead window and 3/7 for team input. Time has zero weight. Failed runs receive no score.

### M1 · Order edits

[Unrounded values](M1.csv)

| Rank | Workflow | Guidance | Early | Score | Peak window | Team input | Time | Pass |
| ---: | --- | :---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | V1 | — | — | 100.0 | 6.59% | 310,459 | 2m 56s | ✓ |
| 2 | V1.5 | — | — | 85.4 | 7.41% | 385,149 | 3m 21s | ✓ |
| 3 | Dex | — | — | 82.9 | 7.51% | 405,635 | 4m 08s | ✓ |
| 4 | pstack | — | — | 79.9 | 6.70% | 561,221 | 4m 16s | ✓ |
| 5 | Ryan | — | — | 71.1 | 8.41% | 505,397 | 3m 36s | ✓ |
| 6 | Codex (empty) | — | — | — | 5.97% | 239,276 | 2m 55s | ✗ |
| 6 | Codex (empty) | — | ✓ | — | 5.87% | 250,547 | 2m 56s | ✗ |

### M2 · Sales reports

[Unrounded values](M2.csv)

| Rank | Workflow | Guidance | Early | Score | Peak window | Team input | Time | Pass |
| ---: | --- | :---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | V1.5 | — | ✓ | 100.0 | 6.90% | 456,151 | 6m 54s | ✓ |
| 2 | Codex | ✓ | ✓ | 85.5 | 7.06% | 660,458 | 7m 13s | ✓ |
| 3 | V1 | ✓ | ✓ | 80.1 | 7.13% | 786,719 | 7m 51s | ✓ |
| 4 | Codex (empty) | — | — | — | 9.33% | 651,657 | 5m 26s | ✗ |
| 4 | Codex (empty) | — | ✓ | — | 6.87% | 421,511 | 5m 46s | ✗ |

### M3 · Schema migration

[Unrounded values](M3.csv)

| Rank | Workflow | Guidance | Early | Score | Peak window | Team input | Time | Pass |
| ---: | --- | :---: | :---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Codex | ✓ | — | 94.1 | 6.91% | 260,481 | 2m 54s | ✓ |
| 2 | Ryan | ✓ | — | 83.2 | 6.99% | 342,415 | 2m 56s | ✓ |
| 3 | Dex | — | ✓ | 81.8 | 6.62% | 393,605 | 3m 58s | ✓ |
| 4 | V1.5 | — | — | 79.7 | 7.53% | 341,926 | 2m 52s | ✓ |
| 5 | pstack | — | ✓ | 69.2 | 6.20% | 923,816 | 4m 36s | ✓ |
| 6 | pstack | ✓ | — | 62.0 | 6.61% | 1,318,942 | 5m 18s | ✓ |
| 7 | Codex (empty) | — | — | — | 7.86% | 349,175 | 5m 03s | ✗ |
| 7 | Codex (empty) | — | ✓ | — | 6.54% | 383,536 | 7m 32s | ✗ |
