# Schema migration · V1.5 and plain Codex

Each row is one attempt on the same Windows host with default compaction, high effort, no repository map and the original Mac test service. The two empty-file runs shared the same owner request, starter, tools, budget and grader. Only V1.5 received its [research instructions](../../v1_5/research.md). Compare workflows within each file condition.

| Workflow | Scenario | Lead peak | Window | Team input | Output | Helpers | Time | Public | Hidden | Pass |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Codex | Full | 17,668 | 6.84% | 296,486 | 5,433 | 0 | 3m 02s | 2/2 | 6/6 | ✓ |
| V1.5 | Full | 19,457 | 7.53% | 341,926 | 4,643 | 0 | 2m 52s | 2/2 | 6/6 | ✓ |
| Codex | Empty | 20,312 | 7.86% | 349,175 | 7,535 | 1 | 5m 03s | 2/2 | 3/6 | ✗ |
| V1.5 | Empty | 22,661 | 8.77% | 747,324 | 11,171 | 2 | 6m 58s | 2/2 | 3/6 | ✗ |

Public and hidden counts exclude the separate schema check and any added regressions. All required checks count toward the verdict. Elapsed time has no weight. Different run times and single observations limit the conclusions.

[Four runs](four_runs.csv) · [V1.5 raw results](raw_results.csv) · [Audit](audit.csv) · [Checks](checks.csv) · [Differences](comparisons.csv) · [Evidence](evidence.zip)
