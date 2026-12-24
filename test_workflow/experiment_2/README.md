# Experiment 2 · Long software releases

**Complete · 42/42 passed on [six missions with directory maps](progressive/scores.html).** [Findings](progressive/findings.md) · [Raw results](progressive/raw_results.csv) · [Matched previous missions](progressive/comparison/comparison.md). The interrupted earlier expansion is excluded.

**Expansion · [Cycle count, campaign funding and project forecasting](workflow_v5/README.md).** Three new missions, all seven workflows. The 21 previous attempts stay in their original directory.

**Earlier comparison · [Seven workflows on three Tryton and Django missions](workflow_v4/README.md).** [Sortable scores](workflow_v4/scores.html) · [Scores CSV](workflow_v4/efficiency.csv).

The [earlier nine attempts](tryton_v3/README.md) and [previous exchange study](opus/revision-v2.md) remain separate. The rest of this page documents the earlier calibration and its runner. Its 96 original assignments are retired. Do not use the historical queue for the replacement.

**[Calibration complete](results/calibration/README.md) · 4/4 deliveries passed, 0/4 reached the workload thresholds.** The 96 scored assignments are designed and unlaunched. See the [context traces](results/calibration/window.html), [evidence review](results/calibration/findings.md) and [project checkpoint](../../HANDOFF.md).

## Question

Can a workflow discover the right constraints from a short request and keep using them correctly as the same release changes? A long project matters only if the lead actually needs a substantial context window. Check this empirically before interpreting any workflow as effective under pressure.

| Case | Role | What changes across four requests |
| --- | --- | --- |
| [C1 · Jetty Supply](cases/C1/README.md) | Calibration only | Partial dispatch, delayed scanners, return credits and backdated freight terms |
| [R1 · Larkspur](cases/R1/README.md) | Held out from model calibration | Analyst feed corrections, dated consensus, earnings comparisons and reproducible historical reports |
| [R2 · Lantern Rooms](cases/R2/README.md) | Held out from model calibration | Recurring bookings, time changes, exceptions and offline tablets |
| [R3 · Nightjar](cases/R3/README.md) | Reserve, unscheduled | Restarted workers, out-of-order receipts, interrupted publishing and changing review rules |

The products and incidents are synthetic. They use Django 5.2.8 at commit `47fe39af56ecd0ad73b9c7562511015e96b91b80`, including its actual framework sources and tests. The product packages use SQLite and local stand-ins for other services. They do not measure real distributed hardware failures or traffic.

## What reaches the agent

1. The lead gets a short request, the common [delivery requirements](../delivery.md), the product checkout and the selected workflow instruction. Plain Codex has no extra research instruction. There is no shared scenario file, introductory answer sheet, prescribed search location or evaluator rubric. Normal operational records, client code, historical tickets, tests and superseded agreements remain discoverable.
2. The guided condition alone adds an `AGENTS.md` map and two optional guides under [maps](maps/). The other condition contains neither. Actual instruction packets, file reads, searches, map exposure and optional guide opens are recorded separately.
3. One implementation lead keeps the same conversation and working tree for all four requests. Each call to `next_request` saves a snapshot and reveals one new message. Helpers see only released messages plus their assignment and the current revision. Only Dex gets its prescribed one-time research handoff, before the first design. There is no forced restart between requests. Automatic compaction stays separate.
4. A single integrated submission is checked after request four. Public checks are available during the task. The grader sees the private checks separately and never returns hidden feedback to the model. Verification requires the supplied checks, a passing added regression, the design checkpoint and a correct hidden suite. The driver records whether the lead checked each exact milestone revision. A missing check is observable even if the final code passes.

The [offline checks](verify.test.mjs) exercise all 100 planned starting packets with test doubles, including early disclosure, altered helper snapshots, duplicate cells, condition pairing and reserved content. These checks make no model calls.

## Model comparison

Each approved Codex-compatible model gets its own evidence directory, calibration and comparisons. The [four calibration slots](calibration.csv) use plain Codex, no added guidance, normal compaction and two fresh repetitions each at medium and high. The [96 held-out assignments](held_out.csv) per model are two releases × six research approaches × two guidance conditions × two compaction conditions × two effort settings. R3 adds no automatic assignments. A different model or provider would need an explicit choice and verification of its supported parameters.

| Setting | Design |
| --- | --- |
| Methods | Codex, [V1](../research/v1.md), [V1.5](../v1_5/research.md), Ryan, pstack and Dex |
| Primary baseline | Codex without added guidance for the same release, effort and compaction |
| Secondary controls | Guided Codex and the same method with exactly one factor changed |
| Compaction | Leave the threshold unset, or request 18,500 tokens in every session |
| Reasoning | Medium and high for every method and helper, held constant within an assignment |
| Proposed shared ceilings | 24 million reported input tokens, 120,000 output tokens, two hours and three concurrent helpers across a release. These upper limits are provisional and do not authorize spending. |

**V1.5** uses the original follow-up research prompt in all 16 assignments. The eight unguided assignments preserve its original setup. The eight guided assignments measure what changes when a map is available with that same prompt. Compare V1 and V1.5 within each block so the release, guidance, effort and compaction setting match.

**Pressure qualification is provisional.** For each calibration run, require four checked, changed milestones and a complete terminal delivery record. The lead must reach at least 40% of its own reported window at least once and at least 30% on five reported inputs. This is a study design choice. No model quality boundary is implied. Assess the actual peak and frequency in the held-out data as well. If a calibration misses, the driver blocks held-out launches. Keep the negative result. Revisit the design with the owner before a new protocol. Never create pressure by injecting filler or making agents read every file.

## Evidence and review

- [Run driver](run.mjs) and [assignment builder](protocol.mjs) pin inputs and runner versions. Windows runs all workspaces, CLI calls, checks and analysis. The [grader](judge.py) uses a [dedicated copy of Django and Python](windows_runtime.py) and [temporary Windows AppContainers](local_check.py). Eight slots allow independent test snapshots. Each gets a distinct identity, read-only access to its staged files, no added network capabilities and a subprocess restriction. [Microsoft documents this isolation model](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-for-legacy-applications-). The launcher's test against a private file and a write attempt passed before calibration. The six starter and reference controls matched 276 earlier Mac check results.
- [Report generator](report.py) processes one model directory into a new output directory. Preserve interrupted attempts, model-specific raw results, per-request peaks, repeated retrieval, checks, corrections, handoffs, compactions, waits, paired differences and audit flags. Average costs only over like-for-like measurements, with denominators. Keep failures in delivery rates. A missing value remains missing.
- Give independent reviewers each task's evaluator-only rubric plus masked snapshots, changes, evidence and tests. Use the [fact table](../data/facts.csv) to record support, discovery, handoff, application, staleness and recovery. An opened document or short context is insufficient evidence of correct use. Automated verdicts and human review remain separate.
- Compare first-attempt delivery and evidence quality before efficiency. Keep elapsed time in the tables with zero scoring or tie-breaking weight. If producing an exploratory efficiency score among passing matches, keep the 4:3 split between peak lead window and team input. Use the best eligible value in the same comparison divided by the observed value for each measure. The peak is one worker's largest measured request. Total input includes repeated and cached history across the whole team. Two held-out releases cannot establish a universal ranking. Comparing this study with the earlier one cannot isolate the effect of removing the shared specification.

## Offline development checks

```powershell
node --test test_workflow/experiment_2/verify.test.mjs
py -3.12 -B -m unittest -v test_workflow.experiment_2.report_test test_workflow.experiment_2.queue_test
```

These checks cannot start a live assignment. [The queue](queue.py) dispatches a bounded number of isolated processes with one assignment each, records timings and checks for reused sessions or incomplete evidence. It requires a separate invocation for each cohort and refuses to repeat existing attempts. The [capacity measurement](capacity.mjs) uses only C1 public tests, without any model calls. Test throughput and concurrent model throughput are separate measurements.
