# Orchestra passed six of six missions

On 24 December 2026 we ran **18 fresh attempts**. All received grades, with zero infrastructure exclusions. Orchestra passed every delivery and its submitted tests caught 91 of 100 seeded defects. The tradeoff was more calls, more total tokens and longer delivery times. This is one attempt per setup on each mission. Repeating the work could change the order.

[Sortable scorecard](results/index.html) · [Per-attempt CSV](results/scorecard.csv) · [Totals](results/by_arm.csv) · [Fault matrix](results/faults.csv) · [Failure analysis](case_review.md) · [Protocol](results/protocol.json)

| Rank | Workflow | Seeded faults caught | Team input | Cached input | Team output | Total tokens | Largest single input | Mean minutes to verified pass | Passed |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Orchestra on Codex | 91/100 | 16,361,372 | 15,397,721 | 153,269 | 16,514,641 | 27,811 | 21.2 | 6/6 |
| 2 | Native pstack on Claude | 77/100 | 10,680,846 | 9,532,795 | 362,352 | 11,043,198 | ~238,434 | 13.1 | 5/6 |
| 3 | Plain Codex | 58/100 | 11,650,807 | 11,425,561 | 67,999 | 11,718,806 | 41,426 | 12.9 | 5/6 |

The original ordering rule uses deliveries first, then faults detected by submitted regressions, including those from a failed submission. Neither elapsed time nor tokens enter the rank. Verified time includes external grading and is averaged over passes only. The full run lasted about 59 minutes with two concurrent slots per system. The time per job includes competition for local resources.

| Mission | Orchestra | Native pstack | Plain Codex |
|---|---:|---:|---:|
| Stock assignments | 16/16 | 13/16 | 10/16 |
| Sales returns | 15/17 | 14/17 | 12/17 |
| Project billing | 15/16 | 10/16 | **Fail** · 4/16 |
| Cycle counting | 13/17 | **Fail** · 13/17 | 9/17 |
| Campaign funding | 16/17 | 13/17 | 12/17 |
| Project forecasting | 16/17 | 14/17 | 11/17 |

Each fraction counts seeded defects exposed by the submitted regression tests. The separate delivery decision requires a submission, passing visible and hidden checks and an effective regression. See [the exact grading rule](grader.mjs) and [portable test controls](../experiment_2/tryton_v3/grade.py#L24-L55). A test must fail by assertion on the faulty version to earn credit. An error, skipped test or failure on a good control does not qualify.

## What made a difference

- **Stock.** One change deliberately allowed removing quantity by itself from a paired correction. Only Orchestra's test removed each field individually and exposed that defect. [Source of the defect](../experiment_2/workflow_v4/missions.py) · [Recorded detections](results/F01-orchestra/grade.json)
- **Billing.** Plain Codex's export lost a date filter. Two different hidden checks caught the same underlying mistake. [Example](case_review.md#f03--plain-codex--billing)
- **Cycle counting.** Pstack rejected a batch involving consecutive dates. This edge case has some ambiguity. The visible suite separately skipped one test, so ignoring that hidden case alone would leave the failed grade unchanged. [Evidence](case_review.md)
- **Review and repair.** Orchestra's first integrated checks passed on F04, F05 and F06. A reviewer still requested a repair on each. Each repair worker added a failing example before editing the implementation. Each final candidate passed its suite and a fresh review. These three new regressions failed the alternate and reference implementations as well, so they contribute no direct points to the 91. Their behavior does not establish why Orchestra won.

## Interpreting usage

Orchestra used 71 isolated sessions, including 50 research, build or repair helpers. Its peak worker input reached 10.8% of 258,400 tokens. Plain Codex reached 16.0% of that capacity. Claude reported a 1,000,000 token window, with an estimated peak of 23.8%. No arm reported a compaction event. This run provides no estimate of how forced or early compaction changes quality.

Total tokens rose by 40.9% against plain Codex. At [OpenAI's published Standard rates](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) for GPT-6.3 Astra, the recorded token counts correspond to roughly 500 credits for Orchestra and 227 for Codex. The calculation uses 200 per million uncached input, 10 per million cached and 1,000 per million output. Included allowances, speed and account settings can change the actual debit. We did not access billing records. We did not apply these rates to Claude.

**The pstack result describes the package as actually used.** All six native sessions loaded the official pinned Claude distribution and read the adapter. They requested zero helpers, opened the Feature playbook on three missions and recorded no playbook read on the others. [Feature calls for delegation](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/harness/pstack/claude-code/skills/poteto-mode/playbooks/feature.md#L3-L12). The observations therefore cannot establish the performance of a fully delegated pstack workflow. Native final model reports agree with aggregate usage. Worker output streams undercounted and were excluded from the totals. [Activity](results/activity.csv) · [Individual windows](results/windows.csv)

The Codex arms used the same model. The native arm changed model and host together. All three used the same project files, four bundled requests, edit restrictions and grader. No extra directory maps or scenario files were supplied. The research-only experiment is [separate](../experiment_2/progressive/findings.md). The study did not run the real CLI patch-delivery path, Arena, an interrupted resume or the initial framing conversation. See [the independent audit](../../workflow/audit/README.md) for their separate evidence.

## Reproducibility

The original study completed at 23:06:29 UTC+8. Before changing Orchestra, the independent checker verified all 30 protocol hashes, 18 terminal assignments, grades and score summaries. In the original study workspace with private fixtures and records, run `node test_workflow/full_stack/verify_records.mjs --final --snapshot` to use the three original [archived source files](snapshot/orchestra). The other 27 still resolve directly. The later [cost experiment](../context_cost/README.md) uses a separate result directory and never enters the rankings.
