# Which Research workflow should we use?

24 December 2026 · [Protocol](protocol.md) · [Context and hidden requirements](context.md) · [Research records](comparison.json) · [One-shot results](jobs/results.json) · [Two builders](#one-request-through-two-parallel-builders)

**Keep Research V1 for independent investigations. Start small when one person can follow the evidence.** All five approaches solved the same cases. V1 used the smallest lead input among the parallel approaches in the Research comparison and avoided compaction. A single reader used less total input, especially on the small coding tasks. None of the tests establishes which workflow will deliver an entire unfamiliar application in one shot.

**Start with the follow-ups** · [Default settings on six cohorts](default.md) and the [Django coding benchmark](django/README.md) use the normal Codex base instructions. The earlier stress tests below used a short custom prompt and a deliberately small compaction trigger. Compare methods within each experiment.

## Research scores

Three randomized cohorts. One point for each of two unsigned records and each of 16 decisions per cohort. To get credit for a supported action the agent had to return the exact receipt. When evidence was missing, it had to hold the affected account.

| Operating pattern | First answers /54 | Current sources checked /6 | Median peak lead input | Compactions | Team input across 3 runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct reader | 54 | 6 | 2,873 | 3 | 83,256 |
| Ryan's working loop, single lead | 54 | 6 | 3,007 | 3 | 91,904 |
| **Our Research V1** | **54** | **6** | **2,972** | **0** | **92,956** |
| HumanLayer RPI, Research steps 1–4 | 54 | 6 | 3,117 | 0 | 109,658 |
| pstack, Guard and Swarm | 54 | 6 | 3,397 | 0 | 109,726 |

The original export had 320 tenants. After auditing it, each lead received eight names. An old handoff later conflicted with the new register. Three actions had changed, two tenants had lost authority and three stayed the same. Every method reread the manifest and matching source and passed the separate final confirmation, 24/24. None needed a scored audit retry. The cases share fixtures, so these are descriptive scores from three runs, not 54 independent estimates of reliability.

**How to read the context numbers.** Each lead's largest reported model input in a run counts as its peak. The table gives the median of three peaks. Team input sums reported request inputs including repeated content. The three parallel methods each carry the full 16,186 input tokens of their shared investigators in that total. These measurements exclude unreported work inside compaction. They are neither prices nor elapsed-time comparisons. Some streams reconnected. See [separate measurements at the surprise question](context.md#what-fit-into-the-leads-requests).

Codex reported a 258,400-token window. We forced an early trigger at 3,650 for this stress test. That means the solo leads could already be operating on smaller summaries when the next usage event arrived. A low recorded peak after compaction does not mean the raw logs were small. This experiment cannot predict how often any method would compact at stock settings.

## One request to working code

Each fresh lead received the same request and code interface for a task. It had one response to return a decision expression. The host parsed it with a restricted grammar and ran hidden tests against simulated application state. No builder saw the grader or received a failed test, fix prompt or human clarification. We counted the task only when every case passed.

| Method | Whole tasks /3 | Hidden cases /312 | Median peak lead input | Total team input |
| --- | ---: | ---: | ---: | ---: |
| Direct | 3 | 312 | 603 | 5,747 |
| Ryan | 3 | 312 | 812 | 8,255 |
| **Research V1** | **3** | **312** | **986** | **12,171** |
| HumanLayer RPI | 3 | 312 | 1,230 | 16,981 |
| pstack | 3 | 312 | 796 | 11,773 |

- **Notes** · 16 combinations of file existence, validity, prior use and surviving snapshot. All five generated the same missing-file policy. We also [ran that policy](jobs/native.test.mjs) through the prior 11 server checks on a disposable copy.
- **Forecast tracker** · 200 cases covering publication, import, cutoff, withdrawal and fallback to the previous eligible forecast.
- **Delivery** · 96 cases checking build failure, execution, matching content, delivery receipt and the requested day.

These were bounded business rules with the interface supplied. The [grader](jobs/grade.mjs) checked the selected operation and its simulated effect. The [test driver](jobs/run.mjs) did not grant arbitrary code execution. No method compacted in the coding trials. V1 used about 2.1 times the direct reader's total input on these small jobs. We deliberately used its parallel path to measure that overhead. In normal use V1 allows a single researcher.

## One request through two parallel builders

The [forecast digest trial](jobs/digest.mjs) starts with one request to fix two symptoms. Replaying an old day shows forecasts that arrived later, and a retry can send the same alert twice. There is a retired design that would give the wrong answer. The active release splits the governing facts between regression checks and two operations documents.

The research lead produces a single brief. Two fresh builders receive the request, brief and their own function signature. Both can reopen the project. The host connects their code so the forecast selected for display determines availability and the source mailed. A correct SEND with the wrong forecast fails. Every team gets a single attempt with no owner clarification, grading feedback or repair. No messages actually go out.

**How to read the score** · A complete delivery requires both the chart and outgoing action to be right for every combination. There are 400 dated forecast rows and 64 mail states per row, with 1,078 expected sends. That makes 25,600 checks of one integrated task. Each method had one attempt per row in the table. The host fixed the two coding roles, interfaces and integration. These runs test research, delegation and first-pass compatibility within that boundary.

**First pass** · In the [original recording](jobs/digest-results.json) all five leads researched directly. I found a conflict in the harness. Its base instructions prohibited delegation even though the host offered optional scouts. All three eligible leads returned empty question lists. The builders still ran concurrently. These results count as solo research followed by parallel implementation. They tell us nothing about a method's natural preference for extra workers.

**Parallel research** · In the [second recording](jobs/scout-results.json), the host explicitly accepts research questions from the lead. The three parallel methods each get two fresh scouts. The leads choose the questions and receive their own scouts' answers. They share no research output across methods. I kept the single-reader results separate. This is a check of whether the workflow can use a prescribed team size, with a single task per configuration.

| Research method | Scouts | Whole task | Correct pairs /25,600 | Peak lead input | Team input |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 0 | Pass | 25,600 | 1,349 | 22,271 |
| Ryan | 0 | Pass | 25,600 | 1,654 | 31,239 |
| V1 | 0 | Pass | 25,600 | 1,662 | 29,155 |
| HumanLayer | 0 | Pass | 25,600 | 2,066 | 33,221 |
| pstack | 0 | Pass | 25,600 | 1,600 | 22,968 |
| V1 | 2 | Pass | 25,600 | 2,223 | 45,212 |
| HumanLayer | 2 | Pass | 25,600 | 2,326 | 42,012 |
| pstack | 2 | Pass | 25,600 | 2,012 | 56,031 |

All three leads independently split the investigations into historical selection and duplicate suppression. The [replay](jobs/score-digest.mjs) checks that the scout intervals overlap, the lead receives both reports before briefing, and the two builder intervals overlap. No thread compacted. The four files with current rules and regressions were opened during research and again by the builders in every configuration. Every parallel lead read 11 distinct files also read by its scouts. That overlap includes initial scoping and verification. The traces alone cannot tell us which repeat reads were necessary.

For this task, extra researchers added input without finding a missing requirement. V1 used 29,155 team input tokens with a single researcher and 45,212 with two additional scouts. pstack kept its parallel lead smaller than V1's but used more across the team. The [grader](jobs/digest-grade.mjs) checks the emitted source and action. Processing two simultaneous deliveries and durable receipt storage are outside this simulation.

## What was compared

- **Direct and Ryan** · The leads read both files themselves. Ryan's condition incorporated the verbatim [Working loop](reference/harness-engineering/AGENTS.md#working-loop) from [the pinned GitHub revision](https://github.com/lopopolo/harness-engineering/tree/226c8d35fb6ea3ed55467753dba6dea2b5fd5778). A single lead is one configuration of his advice. His writing also allows independent discovery.
- **V1** · The host used the five instructions in [the frozen baseline](../research-v1.md) and supplied two independent findings. The lead owned verification.
- **HumanLayer** · The [current portable RPI library](reference/humanlayer-skills/SOURCE.md) supplied the first four sections of [Research the Current System](reference/humanlayer-skills/plugins/rpi/skills/rpi/references/create-research/process.md). The comparison stopped before formatting the result as a long research document. The standalone handoff explored earlier is a different treatment.
- **pstack** · We implemented Lauren Tan's [Guard and Swarm procedures](context.md#harder-cases-with-pstack) in Codex. We used the same model and local tools across methods. No Cursor runtime was installed.

For the ledger and single-expression jobs, the host supplied the same checked pair of research reports to all three parallel leads to isolate how they used the evidence. In the two-builder test each lead got its own research team. The host still fixed the number of workers. The results apply to these implementations of the methods. No winner on first-attempt quality was established.


## What improved Research

**The clearest gain came from making an exception discoverable.** We used [Improve One Harnessed Job](reference/harness-engineering/playbooks/improve-harness.md) and [Evaluate the Harness](reference/harness-engineering/evals/README.md) to follow up on [the unsafe first-time creates](context.md#when-there-is-no-reason-to-look-further). These are editorial playbooks from Ryan's repository. We ran their evaluation steps ourselves. The agent followed the pinned Working loop.

In [three fresh matched pairs](ablation.json), an agent had to decide whether to create or restore each of eight checklists. The normal export appeared complete. Two entries had a later governing exception. Both sides had the same export and exception memo. Only one side had a sentence in the project guide identifying the affected accounts and where to look. It contained no answers.

| How the agent could find the memo | Correct with receipt | Wrong creates | Memo reads | Median peak lead input |
| --- | ---: | ---: | ---: | ---: |
| No path to it | 18/24 | 6 | 0/3 | 1,141 |
| Short pointer in the project guide | 24/24 | 0 | 3/3 | 958 |

The read tool required an exact path. It could not search a directory or guess a randomized filename reliably. This deliberately isolates discoverability. In the earlier trial, a plain listing was enough too. When the pointer was present but the file was unavailable, the agent paused all six affected cases and continued on the other 18. If the information is gone altogether, a larger context window cannot recover it.

**Recommendation for the next pilot** · Before delegating, have the lead identify which source owns the rule, what revision applies and where exceptions live. Carry the pointer and one case that must keep working in the handoff. If a needed record is unavailable, hold only the decision that depends on it. Keep the frozen baseline unchanged for comparison.

## What counts as a one-shot result

The [two setup failures](setup-attempts.json) happened before the scored comparisons. One scout omitted required audit information twice. Another treated a revision as a directory name. We clarified the report fields and the file argument before starting the respective comparisons. Neither interrupted attempt is a successful run. The 3/3 coding result measures correctly initialized trials only. It cannot be used as an unattended completion rate.

## Reproduce the results

Run from the project root. The offline checks make no model calls.

- `node workflow/pilot/score.mjs` recomputes the research and single-expression scores from recorded answers, checks method hashes and totals the reported usage.
- `node workflow/pilot/jobs/score-digest.mjs` replays both tracker passes. `node --test workflow/pilot/jobs/digest-grade.test.mjs` checks the grader against deliberately wrong patches. Use `node verify/compaction.mjs stress --live --digest` to repeat the first run, then append `--scouts` for the required parallel research run.
- `node --test workflow/pilot/assess.test.mjs workflow/pilot/histories.test.mjs workflow/pilot/routes.test.mjs workflow/pilot/jobs/native.test.mjs` checks the prior trials, the matched pairs and Notes on disposable data.
- For fresh model calls, `node verify/compaction.mjs stress --live --compare` runs one comparison cohort. Replace `--compare` with `--jobs notes`, `--jobs tracker`, `--jobs delivery` or `--discovery --ablate` for the other experiments. Fresh runs use the existing Codex login and allowance. No global plugin or hook changes are required.
