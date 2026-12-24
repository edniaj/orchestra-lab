# Can parallel research improve one-shot repairs?

[Compare all five methods with direct Codex on the four-defect case](../baseline.md#hardest-case-only)

24 December 2026 · [Protocol](protocol.md) · [Per-attempt CSV](outcomes.csv) · [Reproduction guide](reproduce.md) · [Default synthetic benchmark](../default.md)

**All 30 first submissions passed.** Direct Codex used the least total input across both settings. It led on five of the six individual comparisons. Ryan’s loop used 268 fewer tokens on the combined task with early compaction. Pstack used less of the main agent’s window than V1 in five of six blocks and less total input in all six. No method won on accuracy.

**The combined task shows when scouts could help.** With normal compaction, V1's largest main-agent request was 18,708 tokens and pstack's was 16,828, compared with 22,703 for direct Codex. That saved 18% and 26% respectively in that agent's window. Across the team, each parallel method used more than twice the input of direct Codex on that task.

**Recommendation for V1** · Keep a single researcher by default. Split an investigation when large, independent sources compete for space in the same agent's window. Use short reports with a source, revision and relevant exception. Reopen the deciding lines before making the change. The [earlier paired trial](../benchmark.md#what-improved-research) shows why a route to exceptions matters. This is a proposed workflow choice. The frozen baseline remains available.

## How to read the numbers

- **Window size** was 258,400 tokens per agent.
- **Window used** estimates the main agent's largest reported input in each ticket. The table shows the median across the three tickets. It excludes any unreported intermediate state. For Dex the main agent is the fresh implementer after the handoff.
- **Total input** sums requests across the three tickets and all team members, including repeated instructions and history. Each scout uses a separate window. This number cannot tell us how full any window was or how much the run cost.
- **Compactions** count completed Codex history compressions. The first number is for the main agent and the second includes all its helpers. The deliberate creation of a new session from a note is recorded separately.

## Default Codex compaction

| Method | Repairs | Window used | Total input | Compactions, main / team |
| --- | ---: | ---: | ---: | ---: |
| Direct Codex | 3/3 | 18,424 (7.1%) | 305,415 | 0 / 0 |
| Ryan’s loop | 3/3 | 20,721 (8.0%) | 492,810 | 0 / 0 |
| **Our Research V1** | 3/3 | 18,708 (7.2%) | 785,353 | 0 / 0 |
| pstack | 3/3 | 16,828 (6.5%) | 744,516 | 0 / 0 |
| Dex + handoff | 3/3 | 20,528 (7.9%) | 1,210,550 | 0 / 0 |

## Early compaction in isolated test threads

| Method | Repairs | Window used | Total input | Compactions, main / team |
| --- | ---: | ---: | ---: | ---: |
| Direct Codex | 3/3 | 18,002 (7.0%) | 315,595 | 2 / 2 |
| Ryan’s loop | 3/3 | 17,860 (6.9%) | 403,797 | 3 / 3 |
| **Our Research V1** | 3/3 | 17,979 (7.0%) | 927,619 | 1 / 4 |
| pstack | 3/3 | 16,599 (6.4%) | 832,611 | 0 / 3 |
| Dex + handoff | 3/3 | 17,607 (6.8%) | 1,300,156 | 3 / 8 |

The normal setting produced zero compactions. In the early condition I asked for a threshold of 18,500 tokens per thread. Across all 48 worker sessions there were 14 distinct completed compactions, each followed by a nonzero usage reading. Summing the team column would count shared scouts multiple times. A reported input can already reflect a compressed summary. These measurements do not reveal the exact maximum immediately before the trigger.

**Does forcing compaction help V1?** V1’s median main input fell from 18,708 to 17,979, while total input rose from 785,353 to 927,619. Only one V1 main agent compacted. Its scouts accounted for three more compactions. Accuracy did not change. Since these are separate model runs with one attempt per cell, the differences do not establish a causal effect. Keep the default for ordinary work.

**What actually reached the agents?** The replay found that all 30 final implementers retrieved excerpts containing every injected line relevant to their ticket. All six Dex receivers also opened the progress document. On the combined task with default settings, V1’s main agent saw 355 distinct source lines its scouts had also seen. Pstack’s saw 269. Some of that overlap may be necessary verification. Ryan's lead used the full 24-call allowance on both combined runs. No worker was missing.

## What was actually tested

I used [Django 5.2.8](https://github.com/django/django/tree/47fe39af56ecd0ad73b9c7562511015e96b91b80). The checkout has 6,907 tracked files and 490,118 Python lines, including tests. The search tool exposed 5,520 text files and all 2,818 Python files. It returned small, numbered excerpts on demand. The agents worked on disposable snapshots with locally injected regressions. No migration, message, deployment or production traffic was involved.

| One owner request | Defects | Upstream checks executed | Skipped | Failures before repair | Extra checks failed before repair |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Disabled fields](forms.json) lose the saved birthday or flag a replacement upload | 2 | 805 | 226 | 4 | 5 of 8 |
| [Database queries](orm.json) drop books on a nested page and in each author’s prefetched list | 2 | 133 | 1 | 3 | 8 of 10 |
| Both requests together | 4 | 938 | 227 | 7 | 13 of 18 |

The joint task reuses the first two tickets. Django counted 1,165 tests there, including 227 skipped. Its three database failures include separate subtest failures. The [additional checks](acceptance.py) covered callable and stale values, editable forms, lazy reads, cached pages, ordering, many-to-many relations, and two queries for either one or four parents. Clean Django passed all 18. Workers could search the upstream tests. They could not read the additional checks or grading code.

**One shot** means one owner request, a fixed patch budget and a single submission with no correction or failed-test feedback. I supplied the number of lines to replace. The lead had to locate the correct files, identify the defects and return complete replacement lines. The host applied and tested the resulting patch. The host chose the research areas in advance. The earlier [two-builder exercise](../benchmark.md#one-request-through-two-parallel-builders) tested the ability to frame research questions and integrate two patches separately.

## What each method received

All conditions used the same model and file tools. Codex used only the ticket and common instructions. Ryan used the [Working loop](../reference/harness-engineering/AGENTS.md#working-loop). [V1](../../research-v1.md) and [pstack](../context.md#harder-cases-with-pstack) received the same pair of scoped scout reports. A [HumanLayer RPI](../reference/humanlayer-skills/SOURCE.md) writer used those reports and created a short note for a fresh implementer. We adapted the [research process](../reference/humanlayer-skills/plugins/rpi/skills/rpi/references/create-research/process.md) and [recovery steps](../reference/humanlayer-skills/plugins/rpi/skills/rpi/references/create-design-discussion/process.md) to code repair. This tests our implementations of the authors’ methods.

The host allowed 24 source calls per worker. That gives an unaided lead 24 opportunities, V1 and pstack 72 per team and Dex 96. We counted both scouts' usage in full for each consumer. The same two scouts physically ran once per block. The experiments compare complete configurations with different amounts of work. They cannot isolate the wording of a prompt.

## Run information

Recorded 24 December 2026 local time in six blocks using Codex CLI `0.180.0-alpha.5.1`, model `gpt-6.3-astra`. The [score file](scores.json) and [per-attempt data](outcomes.csv) retain task identities. The host ran 48 worker sessions. All six blocks exited normally. I generated the two original cases with coding agents. The local protocol was recorded before the calls. Supplemental acceptance checks were written in parallel with the pilot and kept out of the searchable corpus. This was an exploratory study with no independent preregistration or blinding of the evaluator.

### Inspection and controls

The [offline grader](grade.py) checks the submitted edits against the recorded snapshot. The [approved variation](approved.json) passes `self.initial` where the original passes a local variable just assigned from it. I checked [the binding site](https://github.com/django/django/blob/47fe39af56ecd0ad73b9c7562511015e96b91b80/django/forms/boundfield.py#L138-L146) and [the cached property](https://github.com/django/django/blob/47fe39af56ecd0ad73b9c7562511015e96b91b80/django/forms/boundfield.py#L262-L264) before allowing that variant into the disposable runner. Approval controlled execution. Only the same test outcomes could earn credit.

The [grade report](grades.json) distinguishes byte-identical repairs and approved variants. The evaluator reuses an existing result for identical effective code and suite. The study does not represent 30 independent runs of the Django test suite. The [usage audit](usage.json) reconstructs every requested source excerpt. The [combined raw record](records.json) contains the separate worker inputs and outputs, read paths and per-request usage events. [Replay instructions](reproduce.md) include the pinned versions and line-ending requirements.

## What the evidence can support

These are two independent bug reports authored for this experiment and one related stress case. The defects were injected into public, possibly familiar code. We selected them because existing tests fail. The study never asked the agent to choose an architecture from an ambiguous request, write unrestricted multi-file patches, or deploy a service. A correct restoration can draw on remembered code. Opening a source line shows that evidence was available, not that the model reasoned from it.

For a paper, use this as a **pilot** with reproducible measurements. A confirmatory study should use previously unseen issues from multiple projects, independently assigned holdouts, multiple fresh attempts per issue, balanced launch order and a shared budget. Group results by independent issue. Report differences with uncertainty at that level. Predeclare whether the primary endpoint is solved issues, the main agent’s window use, or total input. A suite of 938 passing checks on one patch is still one repair attempt.
