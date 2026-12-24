# Research with default Codex compaction

24 December 2026 · [First three cohorts](normal.json) · [Next three](extended.json) · [Earlier stress benchmark](benchmark.md)

**All 30 submissions were correct. No thread compacted.** Across six cohorts, direct Codex used the least total input and pstack used the smallest share of the main agent’s window. The [Django pilot](django/README.md) separately compares automatic compaction settings on actual code.

Within each cohort, methods shared one request, stale handoff and synthetic files. We scored two unsigned IDs among 320 historical rows and eight current checklist decisions, one point each. Three actions changed, three stood and two required holds. Creating or restoring required the exact receipt. Every lead read both exports, `active.txt` and the register it named.

## Four methods on all six cohorts

The **window size** was 258,400 tokens per agent. To estimate the **window used**, take each main agent’s largest reported input and then the median across runs. **Total input** adds every request from the main agent and helpers, including repeated text. All three figures count tokens.

| Method | Points | Window used¹ | Total input | Extra input per task vs direct¹ |
| --- | ---: | ---: | ---: | ---: |
| Direct Codex | 60/60 | 18,269.5 | 515,179 | 0 |
| Codex with reports (split) | 60/60 | 18,419.5 | 893,272 | +63,016 |
| Research V1 | 60/60 | 16,717.5 | 872,751 | +59,595 |
| pstack | 60/60 | 15,957.5 | 915,966 | +66,798 |

**The ranking changed.** V1’s measured window use was lower in the first three tasks (15,093 vs 15,987 tokens for pstack) and higher in the last three (18,671 vs 15,842). V1 used less of the main agent’s window twice in six tasks and averaged 7,203 fewer team input tokens per task than pstack.

## All six methods on the last three tasks only

| Method | Points | Window used¹ | Total input | Extra input per task vs direct¹ |
| --- | ---: | ---: | ---: | ---: |
| Direct Codex | 30/30 | 18,283 | 266,669 | 0 |
| Codex with reports (split) | 30/30 | 18,421 | 446,446 | +59,926 |
| Research V1 | 30/30 | 18,671 | 449,037 | +60,789 |
| pstack | 30/30 | 15,842 | 479,925 | +71,085 |
| Ryan's Working loop | 30/30 | 18,511 | 275,074 | +2,802 |
| Dex with handoff | 30/30 | 18,770 | 777,861 | +170,397 |

¹ The last column shows the mean difference in total input tokens, rounded. Window use is an estimate from reported model inputs. It omits any unreported internal processing. In `normalA`, V1’s largest input was 15,093 tokens across six requests totaling 87,481, including repeated context. Adding 28,780 and 28,809 for the two readers gives **145,070 team input tokens**. Each receiving team counts both readers in full.

## What changed between methods

Direct Codex and [Ryan Lopopolo's Working loop](reference/harness-engineering/AGENTS.md#working-loop) ran without helpers. Split added only two reports, one per export. [Research V1](../research-v1.md), our [adaptation of Lauren Tan's pstack](context.md#harder-cases-with-pstack) and the Dex writer received those same reports.

We adapted [Dex Horthy's handoff](../../app/notes.html#context/compact) using [HumanLayer RPI 1.1.0](reference/humanlayer-skills/SOURCE.md). The writer received [research steps 1–4](reference/humanlayer-skills/plugins/rpi/skills/rpi/references/create-research/process.md) and a request for a `progress.md` of at most 130 words. A fresh lead received [design discussion steps 1–2](reference/humanlayer-skills/plugins/rpi/skills/rpi/references/create-design-discussion/process.md) and read the note in all three runs. Team input includes the writer, whose separate median peak was 19,000.

## Audit trail

Run `node workflow/pilot/score-normal.mjs` from the project root. The [offline replay](score-normal.mjs) checks instruction hashes, answers, reads and usage. The [trial](normal.mjs) used Codex CLI `0.180.0-alpha.5.1` and `gpt-6.3-astra`. The first setup rejected `isolatedDynamicTools` without explicit base instructions before any model call. The [driver](../../verify/compaction.mjs) then disabled that flag, kept Codex's default base and environment instructions and restricted work to synthetic file reads. The earlier benchmark used a short custom base, multiple turns and a forced trigger. Its input counts are not comparable.

**Excluded from scoring** · One [earlier trace](trigger-trace.json) lost its case header when the investigation changed direction. In the [paired setup](stress.mjs), `raw` ran unforced and `direct` used a 3,650-token trigger. After reading the west export, `raw` reported 4,920 input tokens. `direct` recorded one compaction and then 1,134. This illustrates why a recorded peak can miss the input that triggered compaction.
