# Fresh pilots · 24 December 2026

**Plain Codex passed the automated grader on 3/3. Two handoffs met the reviewers’ checklist.** All 63 final hidden checks passed. The locked runner returned `pilot_stop`. No comparison attempts, repeat attempts or further pilots ran. The sole handoff concern involved an explanation of component responsibilities. Using that omission alone to proceed would give a misleading picture of coding difficulty.

[Explore the context chart](window.html) · [Raw attempt CSV](raw_results.csv) · [Audited scores](regression_scores.csv) · [Review](review.csv) · [Evidence archive](evidence.zip) · [Protocol](../../revision-v2.md)

All three leads started within 0.15 seconds of each other at 16:14:09 UTC+8 and finished by 16:18:38. Each had a separate conversation and project. All used gpt-6.3-astra at medium effort, default compaction and no added map or research workflow. No helper ran. No compaction occurred.

| Pilot | Elapsed | Peak input | Window | Input | Cached subset | Output | Visible | Hidden | Automated pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| P02 · Cable cutting | 268 s | 19,603 | 7.59% | 518,908 | 498,247 | 9,992 | 12/12 | 23/23 | Yes |
| P04 · Cooperative settlement | 247 s | 19,839 | 7.68% | 541,961 | 521,061 | 8,043 | 16/16 | 19/19 | Yes |
| P06 · Equipment scheduling | 207 s | 13,652 | 5.28% | 320,632 | 305,954 | 6,934 | 11/11 | 21/21 | Yes |

Peak input is the largest observed lead input on one call divided by 258,400 tokens. The [159 calls](usage_events.csv) totaled 1,381,501 input tokens, including 1,325,262 cached, and 24,969 output tokens. Time includes verification and carries zero score weight. The [integrity audit](audit.csv) matched three isolated sessions, all 12 stages and the 57 archived files against the frozen protocol. The [automated report](report.md) precedes the separate manual review. Original slots for both scored rounds are still unstarted.

## Why the window stayed small

Across the three pilots the leads directly opened all 25 newly released records. Only one direct read targeted the large Tryton tree, lines 160–172 of project_plan/work.py in P06. Directory listings and snippets are separate in [the exposure log](exposures.csv). The editable starter contained just 48–86 lines per pilot. Even the six proposed comparison missions have 46–108 editable starter lines. [Workload sizes](case_sizes.csv) count the exchange, checks and records separately from the installed upstream source.

The tasks demanded business logic, but most required evidence was local. No conclusion about high-pressure context management, delegation, differences between workflows or production reliability follows from these pilots. A better pressure workload would require changes across existing application modules, migrations, callers and integration tests. Demonstrate the dependency by checking a real failure at each interface.

## What changed during the four requests

| Pilot | First snapshot | Second | Third | Final |
| --- | ---: | ---: | ---: | ---: |
| P02 | 9/9 | 14/14 | 19/19 | 23/23 |
| P04 | 1/6 | 1/10 | 6/15 | 19/19 |
| P06 | 7/7 | 13/13 | 18/18 | 21/21 |

P04 initially rejected every plan name except cooperative. The hidden checks also exercised an ordinary retail plan. The earlier feed did not specify an allowlist and did not explicitly illustrate another plan. The fourth request made the distinction explicit. The lead removed its restriction without receiving hidden feedback. Treat the 23 errors across earlier snapshots as related symptoms. They neither prove forgetting nor measure 23 independent defects. [Stage data](stages.csv) · [Rules and first direct exposure](rule_observations.csv). Exposure alone cannot show comprehension.

## Regression and handoff review

The preselected faults detected by the submitted tests were 7/10 for P02, 5/7 for P04 and 8/11 for P06. All 24 submitted tests passed on both correct controls. The original starter-only rule would have accepted P04 alone. The [corrected rule](../../regression_v2.py) credits the two other suites for detecting real faults. The numbers are diagnostic. These faults differ between missions.

Two independent reviewers inspected anonymized packets without setup labels, automated verdicts or telemetry. They agreed on all 12 labels across three items and reported no likely unblinding. Both found genuine regression coverage on each pilot. For example, P02 checks reallocation and print rollback, P04 checks atomic restatement and P06 checks historical transfers. Both accepted the P02 and P06 handoffs. P04 described functionality and risks but left unclear how the bridge and policy code divided responsibilities. Both reviewers identified a specific source for the final rule in P04 and P06. P02 described the remnant policy without naming the signed record precisely. This is a report-level review. Source support for every individual fact remains unknown.

Keep the original 3/3 automated outcome distinct from the stricter 2/3 including handoff quality. The disagreement between measures is a reason to review workload and clarify the human scoring rule before a new study. These data are separate from the [first cohort](../pilots/README.md), whose recorded 2/3 became 3/3 in an offline replay.
