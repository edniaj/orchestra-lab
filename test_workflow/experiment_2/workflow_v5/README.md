# Experiment 2 · Three additional releases

**Stopped on 24 December at the owner's request.** All 21 assignments had started, eight had submitted and none had final grades. [Interruption record](retired/interrupted.json) · [Archived evidence](retired/interrupted.zip) · [Replacement study](../progressive/scores.html). The material below records the original design. Do not resume the interrupted queue.

**Scope chosen on 24 December 2026.** The [first seven-way comparison](../workflow_v4/results/README.md) had three missions and 21 first attempts. The original Opus design proposed 12 scored missions, then a six-mission version stopped at the pilot gate. the owner chose three additional missions for all seven workflows. This adds 21 fresh attempts. It does not resume the older pilot queue.

## Before the first live score

| Mission | Application work | Regional handoff |
| --- | --- | --- |
| F04 · Cycle count | Reconcile counts and transfers across warehouse bins. | Send the resulting stock movement. |
| F05 · Campaign | Allocate limited promotion funding across amended orders. | Send the funded sale line. |
| F06 · Forecast | Roll up earned value and margin under a contract boundary. | Send the project forecast. |

Each four-request mission starts from the original pinned Tryton and Django sources. Each has its own newly written business requirements, controls and hidden checks. The regional desk still accepts the existing five-field dispatch. These missions introduce a shared requirement to split wide records, validate incoming pieces, handle interleaved and repeated parts, and accept a complete business result in reverse order. No previous patches, reports or grading results enter a checkout. No prewritten scenario guide is supplied. This tests new tasks in related applications, so there are six workloads across two blocks and fewer than six independent codebases.

All seven setups run once on each mission. They use the [same delivery brief](../../study_design/delivery.md), gpt-6.3-astra at medium effort, default automatic compaction, a 24 million input and 120,000 output token limit per attempt and up to three parallel helpers. Only B gets the same map as before. The other arms retain the [existing research recipes](../workflow_v4/README.md). Dex has two lead sessions with both charged. Team input includes cached history. Mean peak is the average across missions of the largest single lead input divided by capacity. Treat the highest of the two Dex peaks as that mission's peak. Record time separately. Use at most 14 simultaneous active leads and eight verification slots on the authorized PC. The launcher checks available allowance and does not buy credits or consume a reset.

The [schedule](schedule.csv) fixes F04–06 and rotates the starting workflow. Validate two correct implementations, compatibility, failure on the starter, omission of each changed source file, each seeded defect, public imports and no-op rejection before live work. Record a signed-by-digest protocol and use a new directory for this block only. A genuine failure counts. Never retry a scored submission. An infrastructure incident pauses admission for review. Plan to evaluate all seven regardless of baseline performance.

## Reading the figures

One delivery passes when the final version passes its supplied and hidden checks and the team authored a test that finds a regression by assertion on the starter or against a seeded fault after passing both controls. Erroring tests earn no seeded detection credit. Track how many seeded defects each team's portable tests detect separately. Preserve evidence and review the masked submissions independently.

Show the original three and the additional three separately. Also show a descriptive combined table across all six, with each mission counted once. Rank by completed deliveries first. Among setups that pass all missions in the selected scope, apply the [same efficiency formula](../../rank.py) using 4/7 weight for the ratio of best eligible mean peak to own mean peak and 3/7 for the corresponding ratio of total team input. Do not average block scores. Time and coverage have zero weight. Display per-mission outcomes, defects caught, and the totals with their denominators. Each setup has only one observation per workload. Comparative cost, context pressure, coverage and reliability are distinct questions.
