# Experiment 2 · Workflow comparison

**Complete · 19/21 passed.** [Sortable scores](scores.html) · [Findings and review](results/README.md) · [Context charts](results/index.html) · [All four views as CSV](efficiency.csv) · [Raw CSV](results/raw_results.csv) · [Individual attempts](progress.html)

The first table compares workflows across stock, sales and billing. Select a mission to recompute the rankings for that mission alone. Select a heading to sort. The [efficiency formula](../../rank.py) gives 4/7 weight to mean peak lead context and 3/7 to cumulative team input. A verified delivery counts first. Seeded defect coverage measures the submitted tests separately. Time has zero weight.

the owner requested all workflows on all tests after the separate [Tryton and Django comparison](../tryton_v3/results/README.md). This block has 21 assignments. Each setup gets the same three four-request missions. The six original-workspace workflows are joined by a seventh map-only reference to make both baseline comparisons available. Earlier study scores do not enter the analysis.

| Arm | What the lead receives | Map |
| --- | --- | --- |
| A · Plain Codex | Common brief | No |
| B · Codex with map | Common brief and [index](../tryton_v3/application-map.md) supplied to every worker | Yes |
| C · V1 | Common brief and [V1](../../research/v1.md) | No |
| D · V1.5 | Common brief and [V1.5](../../v1_5/research.md) | No |
| R · Ryan | Common brief and [Ryan adaptation](../../research/ryan.md) | No |
| P · pstack | Common brief and [pstack adaptation](../../research/pstack.md) | No |
| X · Dex | Common brief and [Dex adaptation](../../research/dex.md), with a fresh implementer | No |

All participants use the same gpt-6.3-astra model at medium effort with default automatic compaction. The recipes are project adaptations. No claim is made about running entire third-party libraries. All get the [delivery requirements](../../study_design/delivery.md), separate checkouts, identical code, records, interfaces, check access and per-attempt limits. Only B receives the component map. No SCENARIO.md or advance solution instructions. Context goes to the Dex implementer via the generated research note after the first request. The incoming lead reopens source and handles all four requests. Both lead sessions count. All arms may use up to three helpers simultaneously.

## Workload and launch decision

Three new releases build on the prior applications. F01 involves cold-store stock assignments. F02 covers sale returns with historical pricing. F03 handles project billing and payroll. Each includes the earlier integration requirements plus partial corrections with revision checks, explicit field removal, coupled domain fields, transactional rollback and replay. These overlap earlier tasks and are analyzed as a separate block. No participant sees a previous implementation.

The [schedule](schedule.csv) fixes one attempt per slot. All seven setups run on each mission with at most 14 open leads and eight isolated verification slots. Each attempt can use 24 million cumulative input tokens, 120,000 output tokens and two hours including grading. Release order is the same. The ordering of setups rotates. All first outcomes count regardless of baseline performance. There is no difficulty gate or performance-based retry. A verified infrastructure incident pauses further admissions for review. Preserve every affected observation. Pending work stays distinct from genuine failures. Previously launched slots cannot be overwritten. The launcher checks the existing CLI allowance before each group. This public copy only reads the current allowance. Automatic resets are disabled.

## Evidence and grading

The protocol locks the scripts, fixtures, source catalog, database snapshots, controls and research text before the first live attempt. An automated pass requires all four releases, a final submission within budget, final visible and hidden checks passing, and a new passing test that catches an actual regression by assertion. Keep the original rule accepting a starter detection or a detection of a frozen seeded defect after the same test passed both correct controls. The latter measures the breadth of regression coverage separately. Do not count import and setup failures as behavioral detections. The [fixture correction](../tryton_v3/fixture-incident.md) is included up front for all seven, with a dedicated import and discovery control. Review report completeness independently. Do not change outcomes based on speed.

Report per-mission outcomes on the first attempt, then aggregate over the same three missions. Compare with fresh A and C. Never pool this sample with the old nine. Wall time includes queues and verification. Lead window use is maximum observed input for a single lead call divided by its reported capacity. Team input adds all calls, including repeated cached tokens. Compare elapsed time, helper work, compactions, output and coverage separately. A single run on each of three related tasks cannot establish a universal ranking.
