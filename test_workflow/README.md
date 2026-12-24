# Large-repository orchestration experiment

**Complete · 42/42 passed on [six missions with progressive disclosure](experiment_2/progressive/scores.html).** [Findings](experiment_2/progressive/findings.md) · [Raw results](experiment_2/progressive/raw_results.csv) · [Repository map](experiment_2/progressive/repo/AGENTS.md) · [Local guide use](experiment_2/progressive/map_access.csv)

**Original study** · [Seven workflows across stock, sales and billing](experiment_2/workflow_v4/README.md) · [Sortable scores](experiment_2/workflow_v4/scores.html) · [Scores CSV](experiment_2/workflow_v4/efficiency.csv). Each setup gets all three missions. The ranking excludes time.

**Earlier comparison** · [Tryton and Django, nine first attempts](experiment_2/tryton_v3/README.md). The [earlier difficulty check](experiment_2/opus/results/pilots-v2/README.md) stopped its own cohort. Each study has its own results.

[Findings](experiment_2/tryton_v3/results/README.md) · [Interactive results](experiment_2/tryton_v3/results/reviewed.html) · [Scorecard CSV](experiment_2/tryton_v3/results/scorecard.csv) · [Grader correction](experiment_2/tryton_v3/fixture-incident.md)

**Archived Experiment 1 protocol · 24 December 2026.** The [four application cases and local grader](cases/README.md) and [orchestration runner](runner/README.md) are in this directory. Wave 0 checks the starter and proposed fix for each mission. Wave 1 covers the 20 M4 rows. Wave 2 originally scheduled 60 remaining rows. The [80 planned attempts](matrix.csv) contain assignments only. The [results](results/README.md) document what actually ran. The [earlier pilot](../workflow/pilot/baseline.md) and its [historical CSVs](../workflow/pilot/django/exports/README.md) are archived.

## Decision

Can a team deliver a difficult change from one request more reliably or sooner than direct Codex? When accuracy is tied, does parallel research leave the main agent more usable space at an acceptable cost in total work?

Use a pinned [Django 5.2.8 checkout](https://github.com/django/django/tree/47fe39af56ecd0ad73b9c7562511015e96b91b80) with 6,907 tracked files and 490,118 Python lines including tests. Preserve the clean checkout at `.benchmarks/django-5.2.8`. Work in disposable, production-like copies with seeded databases, fake services and reproducible faults. Nothing reaches real users, accounts or production infrastructure.

## Four owner requests

These synthetic application scenarios run against the pinned framework. They describe deliberately injected app defects. The submitted code lives under `pilotapp/`. The framework is a fixed dependency. Each lead receives one owner request, the corresponding project snapshot, standard environment instructions, the [shared delivery requirements](delivery.md) and any assigned research instructions. The paragraphs below each ticket are evaluator material. Keep this plan, the solution, hidden checks and other attempts outside its workspace.

### M1 · Finish a failed order edit safely

> Our support team edits an order and its line items from the admin site. Sometimes a failed save changes the order total but leaves the original items. When the agent corrects the form and retries, we occasionally get two confirmations. Make the edit reliable on both stores. Keep the operator's input when validation fails.

The fixture uses two database aliases, a router, related admin forms and a captured confirmation queue. Check a valid edit, an invalid row, an exception after the parent write, a rolled-back inner transaction, a retry and a write routed to the second store. Require coherent totals, no stray rows or notifications on failure, exactly one confirmation after a successful commit and no writes to the wrong database.

### M2 · Make the daily report reconcile

> The daily sales report, detail view and CSV disagree on which sales belong to a store's local day. The discrepancy gets worse when a sale has several tags or a refund. Fix the totals and keep the report practical for our largest store.

Use timestamped sales with multiple related rows. Include two different sales with identical amounts. Compare all three surfaces to an independently calculated ledger across local midnight, both daylight-saving transitions, refunds and empty periods. Vary row counts, tag fan-out and ordering. Require stable pagination and a bounded query count. Measure query growth and runtime separately. A blanket removal of duplicate amounts must fail.

### M3 · Recover an interrupted schema rollout

> We are renaming a catalog field and keeping a uniqueness rule. Some stores are still on the old version. One upgrade stopped halfway. We need to finish the rollout without losing records and still be able to roll back.

Start from fresh, populated and partially advanced schema states. Use the same versioned migration graph and two database aliases. Check forward migration, interruption at a reproducible safe boundary, resume, repeat, reverse and reapply. Verify row identity, preserved values, constraints, writes from compatible clients and no changes to the other alias. Run against the actual database backend claimed in the result. Do not infer PostgreSQL behavior from SQLite alone.

### M4 · Stop abandoned exports from exhausting workers

> Large CSV downloads tie up workers after users close the page. A later download may stall. Keep downloads streaming, preserve the file contents and release resources when a client disconnects. Both our older and newer deployments still serve exports.

Use controlled synchronous and asynchronous servers with a slow, instrumented stream. Check first-byte delivery before the last batch is ready, bounded memory growth, byte equality on completion and exactly-once cleanup on disconnect or iterator error. Repeat cancellations, check the next healthy export and compare open resources against an idle control. Include an ordinary non-streaming response as a regression check.

**Continuity subcase for M4 only.** Simulate the same planned worker replacement for all methods at the end of research, before architecture and implementation. Tell all leads from the start that only the original ticket, current repo and their saved work will survive. Save time and tokens on both sides. Do not require a second restart for a method that already hands off there. This deliberate interruption is separate from automatic compaction. Report M4 on its own as well as in the full table.

## What agents decide

One owner message starts the clock. The lead chooses the relevant evidence, whether to split work, which questions to ask and which files each builder may change. It may run local checks, correct mistakes and reintegrate before its single final submission. The harness supplies no changed-line count, file list, predetermined subtask split, matching scout reports or hints from the hidden grader.

For example, the lead on M1 might investigate admin validation, database transactions and confirmation delivery concurrently. The team then agrees what constitutes a committed edit. It can split independent patches into worktrees, assign one owner for shared files, integrate them and verify the result as a whole. A lead that can settle the question directly may skip extra workers. This example stays in the evaluator material.

Every agent can navigate the same repository independently. A useful assignment carries the exact question, goal, constraints, revision and desired evidence. A useful return identifies the finding, authoritative source, check performed and uncertainty. Record observable assignments, source calls, handoffs and code changes. Do not collect private reasoning.

## Matched conditions

| Factor | Design |
| --- | --- |
| Research methods | Standard Codex, our V1, Ryan's Working loop, pstack, Dex / HumanLayer RPI |
| Project guidance | Original project and a version with progressive disclosure |
| Codex compaction | `default_compaction` and `early_compaction` |
| Workload | Four independent missions, one first attempt per cell |
| Count | 80 attempts. Codex without Guidance gets 8 and Codex with Guidance gets 8. V1, Ryan, pstack and Dex each get 16. |

### What stays identical

Every row uses the same [delivery.md](delivery.md) verbatim. Give both Codex controls the full architecture and testing work. Each team designs its own component boundaries, interfaces, compatibility and failure behavior, decomposes the work, builds and integrates the change, adds regression coverage and verifies the same acceptance criteria. A researcher can supply evidence. No team receives a prewritten design, suggested fix or hidden checks.

Use the same model, reasoning setting, tool permissions, available helpers, time and team token limits, visible tests, fixture state and independent grader within each mission and compaction condition. Allow all leads to delegate. Record actual choices and charge all work. Match resources and required outputs, leaving the research strategy free to vary. The common brief makes this a comparison of research methods under the same engineering requirements. It does not measure Codex responding to a bare ticket.

### Two Codex controls

- **Codex without Guidance** is the primary baseline for every row. It gets the ordinary repo, standard documentation and tests. It has no added map, prescribed research process or assigned scouts.
- **Codex with Guidance** gets the identical Codex prompt plus the [repository map](guidance/README.md) and optional guides. Its eight attempts already occupy the guided Codex slots. Use the [eight pairings](guidance-pairs.csv) to measure guidance alone.

The matrix sets `baseline_id` and `plain_codex_id` to the unguided Codex attempt for that mission and compaction. Use `same_setup_codex_id` to isolate the method within a repo setup. Use `guided_codex_id` for the guided reference and `same_method_other_setup_id` for a method’s own guidance effect. Both Codex controls have an empty `research_spec`.

### What changes during research

Append only the [V1](research/v1.md), [Ryan](research/ryan.md), [pstack](research/pstack.md) or [Dex](research/dex.md) text selected by the matrix. The delivery brief remains in force after handoffs. These are research-only adaptations. Do not load the full upstream workflow into the delivery stages.

**V1** uses the [agreed research loop](../workflow/research-v1.md), optional parallel inquiries, evidence checks and a checkpoint at material decisions. **Ryan** uses the [Working loop](../workflow/pilot/reference/harness-engineering/AGENTS.md#working-loop), including optional guidance as unresolved decisions arise. **pstack** uses the [context guard and swarm procedures](../workflow/pilot/context.md#harder-cases-with-pstack). **Dex** uses the [pinned RPI library](../workflow/pilot/reference/humanlayer-skills/SOURCE.md), bounded investigation and a saved research handoff for the implementer. Freeze the exact prompts and tool permissions before execution. These are adaptations running in Codex. The common-environment comparison does not rank native products.

**Original** retains normal documentation, local tests and required constraints. **Guided** adds a short root AGENTS.md with paths to owner modules, existing rules, verification commands and optional topic guides. Make the root available at startup and load detailed material on demand. A separate author prepared the map from the clean project without the tickets or solutions. No answer-specific hints. Both setups allow task-local checkpoints and contain the same governing facts. Measure whether agents actually open and apply relevant guidance. Record authoring and upkeep separately.

**Default** leaves the Codex compaction threshold unset. **Early** requests 18,500 tokens in every participating thread, including helpers, as in the Django pilot. Neither changes the global configuration or window capacity. Record actual completed compactions by role. A handoff to another agent is a separate event. Lower reported inputs after a compaction can hide a larger preceding state.

## How to run fairly when approved

1. Freeze each failing snapshot, known-good control, acceptance checks, timing rules and source-of-truth rubric before opening attempts. Prove the broken control fails and a valid repair passes. Keep visible developer tests available. Protect hidden checks and verify test integrity on a clean evaluator copy.
2. Use one fixed model build, toolchain, backing services, resource limits and team-wide budget per attempt. Proposed pilot ceilings are 30 minutes, 1.5 million reported input tokens, 40,000 output tokens and at most three active helpers per lead. Validate feasibility on a separate calibration fixture before freezing. Report a cap hit as a failed delivery. Do not grant each helper a fresh team budget.
3. Pin the shared delivery text, ticket, environment, visible tests and independent evaluator by content hash. Record which instructions and tools each lead actually received, including at restart. Flag a mismatch as a protocol deviation before interpreting the pair. Give each team a fresh environment with no shared reports, conversation history or artifacts from prior attempts. Prewarm identical dependencies. Run competing methods separately on equivalent hardware. Only workers within a team may overlap. Follow the counterbalanced assignment order in the matrix. Keep queue delays and cache availability visible.
4. Permit a real multi-file patch, new tests and internal fix loops. One shot means no owner rescue, hidden-test feedback or second submission. Score extra clarification on these fully specified tickets as an assisted attempt. Stop and flag genuinely ambiguous fixtures for adjudication across all methods.
5. Capture failures, timeouts, no submissions and blocked environments. Separate infrastructure failures from model mistakes and report them in the operational denominator. Do not silently replace a failed attempt. Score the final integrated tree independently with anonymous method IDs.
6. Before launching anything, verify the runner supports actual delegation, isolated writes, integration, scoped tests, checkpoints and time accounting. The old Django line-replacement driver cannot run this protocol. The [runner](runner/README.md) links the new application grader to scoped checks, lead handoffs and per-agent telemetry. No automatic runs are configured.

## Scorecard

| Question | Measurement |
| --- | --- |
| Did it ship in one shot? | Primary outcome is a submitted, integrated change that passes every critical behavior, regression, data-integrity and performance gate without human help. Publish pass counts and failure categories. |
| How long did the owner wait? | Elapsed wall time from ticket release to the final independent verification result. Include research, waiting, handoffs, builds, retries, integration and verification. Separate time to first patch, time to ready submission, verification time, failed-run duration and the sum of all worker durations. Parallel seconds count once on the wall clock. |
| How much work did it consume? | Main and helper input and output tokens separately, plus totals across all calls, including failed attempts. Report cached input as a subset if available. Show tokens per verified success with the full attempt cost in the numerator. Show cost only if measured or priced with an explicit model tariff. |
| How full was the window? | Largest reported input per agent in tokens and as a share of its reported capacity. Separate main agent and busiest worker, before and after any compaction. Never add separate windows together. |
| How much was repeated? | Count repeated source excerpts at the same revision, the main agent's overlap with scouts, and known irrelevant retrieval. Separate necessary rechecks from avoidable duplication. These are indicators of clutter, not a direct observation of the model's internal context. |
| Was the context useful? | Measure the critical facts correctly applied before each decision, supported claims, missed requirements, use of stale facts, and recovery after a handoff. Use the independent rubric below. |
| Was parallelism worth it? | Record who spawned whom, why in the assignment, overlapping intervals, redundant reads, waiting, merge conflicts, rework and regressions found at integration. Compare final outcomes, wall time and team input with matched Codex. |
| Where did it break? | Diagnose the earliest evidenced miss in framing, research, planning, handoff, implementation, integration or verification. Record unknown when traces cannot separate causes. |

### How to judge context quality

Before a run, list the required facts for each critical decision, their authoritative sources, acceptable equivalents and any stale alternatives. Assign a blinded reviewer to compare the observable patch, test evidence and handoffs with that list. A retrieved file alone earns no credit for applying a rule.

For example, an edit that rolls back must leave zero confirmation messages. A scout may find that rule and the builder may still omit it. Score discovery, handoff and behavior separately. Report applied facts / required facts, supported factual claims / checkable claims, critical misses and stale decisions as separate numbers. For a planned restart, also report the facts recovered / facts needed after restart. Mark absent measurements as unavailable. Do not give a correctness bonus for a shorter context.

### Interpretation

Show all methods together with raw measurements and deltas from Codex without Guidance for the same mission and compaction. Also compare each guided method directly to Codex with Guidance. A guided V1 win over plain Codex alone cannot tell us whether the map or V1 helped.

| Comparison | Question |
| --- | --- |
| Guided Codex vs plain Codex | How much did the documentation help by itself? |
| V1 vs Codex on the same repo setup | What did V1 add under those conditions? |
| Guided V1 vs plain V1 | How much did the documentation help V1? |
| V1's guidance change minus Codex's guidance change | Did V1 benefit more from the map than Codex did? |

Repeat the last three comparisons for Ryan, pstack and Dex. Use paired raw differences for each metric, with lower time and token use favorable at equal quality. Always show default and early results separately. Do not treat hidden assertions or four configurations of the same mission as independent tasks.

This first wave is a pilot. Four distinct missions with one attempt per cell cannot support a universal winner or reliable tail latency estimates. Later confirmation would need unseen tasks, repeated fresh attempts, separate calibration and analysis clustered by mission. A future paper should preserve model versions, environments, prompt hashes, exclusions and raw measurements.
