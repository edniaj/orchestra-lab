# Experiment 2 · Does a map or V1 improve delivery?

**Current comparison · [Nine matched Tryton and Django attempts](../experiment_2/tryton_v3/README.md).** It keeps every first attempt even if plain Codex fails. The rest of this page describes the older exchange study and its separate stopping rules.

**Stopped after the fresh pilots.** See the [3/3 automated result and handoff review](../experiment_2/opus/results/pilots-v2/README.md) and [interactive window report](../experiment_2/opus/results/pilots-v2/window.html). No comparison scores exist.

**The [revised study](../experiment_2/opus/revision-v2.md) covers three fresh pilots and up to 18 scored runs.** The [original results](../experiment_2/opus/results/pilots/README.md) remain separate. The comparison only proceeds after one or two fresh passes. No second round is authorized.

[Interactive comparison](compare.html) · [Original pilot schedule](pilots.csv) · [Original scored schedule](layout.csv) · [Current allocation and stopping rules](allocation.md)

## First study

| Setup | What the team gets | What it measures |
| --- | --- | --- |
| A · Plain Codex | Ordinary project, owner messages and shared delivery requirements | Baseline |
| B · Codex + app map | A plus a short [index of the application](../experiment_2/opus/application-map.md) | Compare B with A for the effect of offering a map |
| C · V1 without a map | A plus our [V1 research workflow](../research/v1.md) | Compare C with A for the effect of V1 |

Use one fixed Codex model build at **medium reasoning and default compaction**. No optional guides, no early compaction and no guided V1 in this study. All product requirements must be discoverable from ordinary records, messages or observable behavior in every setup.

**Three pilots test difficulty.** P02, P04 and P06 cover stock, finance and service. Stop on zero or three passes. One or two passes qualify for the approved first round.

**Round one pairs A, B and C on six other missions.** Each attempt has four successive owner messages and one final submission. The two-repeat comparison remains incomplete under this budget. Findings are exploratory, with no adoption decision or compaction trigger.

## What changes inside the experiment

- The new product is a custom partner exchange using Tryton 7.0.64, Tryton modules and SQLite. The [staged Tryton source](../experiment_2/opus/product.json) contains 128,454 Python lines and 55,681 XML lines excluding tests. These counts describe the available source. Actual work on the exchange determines how much of that source matters.
- Release messages and genuinely new records when due. Keep the same engineering obligations for all participants while removing the scripted research sequence and mandatory pre-edit design note. [Common outcome brief](delivery.md)
- Require a traceable source for every hidden check. Verify the grader against two different correct implementations and known faults. [Example and admission checklist](workload.md)
- Report first-launch success and valid outcomes separately, then peak lead window use, team inputs and outputs, time to verified delivery and evidence quality. Time has zero weight. There is no minimum occupancy requirement. [Scorecard](grading.md) · [Offline analysis](../experiment_2/opus/ANALYSIS.md)

## Separate workflow comparison

the owner selected a separate follow-up comparing **V1.5, Ryan, pstack and Dex** with fresh Codex and V1 references. It has no slots or launch approval here. These are workflows using the same underlying model. Claude served as a design reviewer. [Follow-up plan and scope](comparison.md)

the owner halved the [original Opus 5.6 Max design](../study_design_prior72/README.md) while retaining its two comparisons. The [four prior calibrations](../experiment_2/results/calibration/README.md), [retired 96 assignments](../experiment_2/held_out.csv) and [earlier committee proposal](../study_design_prior96/README.md) remain separate.

[Committee review](review.md) · [Evidence audit](evidence.md) · [Deferred compaction study](stress.md)
