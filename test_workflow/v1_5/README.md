# V1.5 · Experiment 1 follow-up

the owner asked to remove guidance and Dex-style checkpoint instructions from V1, then compare against the saved trials without rerunning the other methods. The [five named attempts](plan.csv) reuse Experiment 1. This is separate from [Experiment 2](../experiment_2/README.md).

| Element | V1.5 choice |
| --- | --- |
| [Research prompt](research.md) | Keep behavior tracing, a small distinguishing check, optional parallel researchers and evidence reconciliation. |
| [Original V1](../research/v1.md) | Delete the required-guidance and optional-guide sentences and the detailed checkpoint and recovery paragraph. No separate RPI plugin or research script. |
| Guidance | Original checkout for every run. No added root map or optional topic guides. |
| Shared requirements | Same specification, design before coding, tests, mandatory download handoff and verification. These are common to all Experiment 1 methods. |
| Dynamic context | The agent can still choose to look up a source, delegate, write notes or revisit evidence. Those tools remain available. |

Three same-setup pairs with V1 exist, covering two distinct bugs. The report task compares with **guided V1** and plain Codex. The schema task compares only with plain Codex. Both guided and original V1 ran the download task twice. The same V1.5 attempt is the comparator for both older setups at a given compaction setting.

[The launcher](run.mjs) verifies that the extracted attempt function matches the frozen driver, using identical imports redirected to the original modules. It checks the prompt deletion against the original, the identical delivery brief, the environment and calibrated controls. The original protocol hashes and a separate follow-up receipt are archived per launch. This follow-up is exploratory. Several prompt clauses changed at once, and elapsed times differ in concurrent machine load.

[Comparison tables](../results/v1_5/report.md) · [Unrounded measurements](../results/v1_5/raw_results.csv) · [Pair differences](../results/v1_5/comparisons.csv)
