# Experiment 2 · Does a map or V1 improve delivery?

**Opus 5.6 Max design selected · execution paused.** This supersedes the [old committee proposal](../study_design_prior96/README.md) and the unlaunched [original 96 assignments](../experiment_2/held_out.csv). Keep the four previous calibrations as historical evidence. They are ineligible for the new pilot.

[Interactive comparison](compare.html) · [6 pilot slots](pilots.csv) · [72 scored slots](layout.csv)

## First study

| Setup | What the team gets | What it measures |
| --- | --- | --- |
| A · Plain Codex | Ordinary project, owner messages and shared delivery requirements | Baseline |
| B · Codex + app map | A plus a short index of the application | Compare B with A for the effect of the map |
| C · V1 without a map | A plus our [V1 research workflow](../research/v1.md) | Compare C with A for the effect of V1 |

Use one fixed Codex model build at **medium reasoning and default compaction**. No optional guides, no early compaction and no guided V1 in this study. All product requirements must be discoverable from ordinary records, messages or observable behavior in every setup.

**6 unscored pilots → 36 scored attempts → up to 36 repeats.** Six separate pilot missions check difficulty. Use 12 new scored missions, three setups and up to two fresh attempts per setup. Each mission has four successive messages and counts as one paired result. [Gates, allocation and decision rules](allocation.md)

## What changes inside the experiment

- Replace the small application embedded in Django with substantive work in a large application. Opus suggested around 200,000 application lines as a planning target. A suitable product has yet to be selected. Test migrations, permissions, compatibility, stale data and reversed decisions.
- Release messages and genuinely new records when due. Keep the same engineering obligations for all participants while removing the scripted research sequence and mandatory pre-edit design note. [Common outcome brief](delivery.md)
- Require a traceable source for every hidden check. Verify the grader against two different correct implementations and known faults. [Example and admission checklist](workload.md)
- Measure correctness first, then peak lead window use and total team tokens. Record elapsed time without scoring it. Drop the 40% occupancy requirement for production. [Scorecard](grading.md)

## Separate workflow comparison

the owner selected a follow-up comparing **V1.5, Ryan, pstack and Dex** with fresh Codex and V1 references. It is outside the 72 main slots. These are workflows using the same underlying model. Claude served as a design reviewer. [Follow-up plan and scope](comparison.md)

**Current status.** Design and offline schedules only. The original runner still targets the retired protocol. No new fixtures, grader, model runs or queue launches. A new implementation and explicit launch approval are required.

[Committee review](review.md) · [Evidence audit](evidence.md) · [Deferred compaction study](stress.md)
