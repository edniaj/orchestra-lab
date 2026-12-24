# Seven workflows across three releases · 24 December 2026

**19 of 21 first attempts passed.** All seven passed stock and sales. Five passed billing. All runs used gpt-6.3-astra, medium effort and default compaction. Each cell is a single attempt with four successive requests. Only Codex + map got the added application map. This comparison stands alone from the earlier nine attempts.

[Sortable all-mission scores](../scores.html) · [Context charts](index.html) · [All attempts](report.md) · [Scores CSV](../efficiency.csv) · [Raw CSV](raw_results.csv) · [Review](review.csv) · [Evidence](evidence.zip) · [Receipt](receipt.json)

## What the teams delivered

The three middle columns count deliberately introduced bugs caught by the tests the team wrote. Hidden checks measure whether the submitted code worked. Each team passed all 10 supplied examples.

| Workflow | Efficiency /100 | Stock /16 | Sales /17 | Billing /16 | Total bugs caught /49 | Hidden /95 | Missions passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dex | 99.86 | 15 | 12 | 12 | 39 | 95 | 3/3 |
| Plain Codex | 97.60 | 16 | 9 | 8 | 33 | 95 | 3/3 |
| Codex + map | 95.12 | 14 | 11 | 13 | 38 | 95 | 3/3 |
| V1.5 | 93.37 | 15 | 9 | 7 | 31 | 95 | 3/3 |
| V1 | 84.76 | 12 | 15 | 14 | 41 | 95 | 3/3 |
| pstack | — | 16 | 16 | 10 | 42 | 93 | 2/3 |
| Ryan | — | 16 | 12 | 9 | 37 | 93 | 2/3 |

Only workflows that passed every selected mission receive an efficiency score. Among those, the [formula](../../../rank.py) weights the lowest mean peak divided by the workflow's own mean peak by 4/7, and the lowest team input divided by its own team input by 3/7. Time and fault coverage are separate. Efficiency leaders by mission were Codex + map on stock (98.81), Dex on sales (100), and V1 on billing (98.05). The aggregate is recomputed over all three missions. The final reference for context changed when pstack failed billing.

- **Dex** used 5.6% less total input than plain Codex, with nearly identical average peak context and six more bugs caught. Its uncached input was higher, 332,016 versus 290,298. The calculation counts both Dex lead sessions and uses the larger of their individual peaks.
- **V1** caught eight more bugs than plain Codex while using 19.7% more input. V1.5 saved 15.3% input relative to V1 but caught ten fewer bugs. On billing alone, V1 caught 14 and V1.5 caught seven.
- **Codex + map** used 5.6% more total input than plain Codex across the three attempts. It had the lowest uncached input, 217,297. These data do not establish a general effect of maps.
- **pstack** had the smallest mean peak at 13.32% and caught the most seeded defects. Its billing submission still produced an incorrect amount. Time to submit is separate from grading time and includes any contention for shared resources.

## Why billing failed

The [sample](../../tryton_v3/project/bridge_probe.txt) has one hour on February 1 and 90 minutes on February 2. A statement starting February 2 should cost 29.25 and bill 60.00. Ryan and pstack both exported the full 2.5 hours, producing 48.75 and 100.00. The same bug affected the original delivery and the correction. Each lost two hidden checks on one mission.

Both implementations reopened an existing record under the export settings, losing its date filter. See F03-1-R in the [archive](evidence.zip) at changes.json, submitted trytond/model/modelstorage.py lines 867–873. F03-1-P did it in trytond/modules/project/work.py lines 367–371. Their own regression examples used a different order of selecting and exporting. The [statement and billing agreements](../../tryton_v3/project/pack.py) and [export agreement](../../tryton_v3/bridge.py) require the selected result to survive the handoff. The records do not spell out the exact internal call sequence. No grade was changed.

## What this can tell us

The largest single lead call used 46,055 of 258,400 tokens (17.82%). No automatic compactions occurred. These runs measure context use under moderate load and cannot establish recovery after automatic compaction. Team input sums lead and helper calls, including repeated and cached history. It is neither a price estimate nor the context used by a single lead. The three handoffs belong to the planned Dex research sessions.

All 343 [seeded defect replays](mutants.csv) ran. The [regression results](regression_scores.csv) show 269 of 327 passing test IDs also passed both correct implementations. The other 58 were excluded from seeded detection credit. Errors from incompatible tests were excluded per test. An assertion failure on the starter can independently satisfy the delivery requirement. Every credited seeded detection had an authored assertion. No team's portable tests caught the sales currency eligibility fault or the billing fault that allowed changing a previously invoiced cost after a rate correction. That is a gap in regression coverage even where submitted implementations passed.

Two masked reviewers independently read all 21 reports and authored tests. Both found behavioral assertions in every packet. They agreed 20 reports covered the requested handoff. On Dex sales, one considered the description of rejected deliveries and rollback incomplete. Neither found a named final rule source or a likely disclosure of workflow identity. Five reports omitted the qualifier that paired fields may both be absent. The V1.5 stock example had one three-unit commitment. [Review rows](review.csv) include one example method per reviewer and the shared follow-up notes. The separate review leaves the automated grades and original review flags intact.

## Reproducibility

[Protocol](../README.md) · [Paired differences](paired.csv) · [Setup totals](arm_summary.csv) · [Individual calls](usage_events.csv) · [Audit](audit.csv)

The evidence covers 84 requests, 122 isolated sessions, 98 helper assignments and 4,963 measured model calls. The collector validated all 885 original files against the archived digests. The [score check](../check_scores.py) cross-checks 28 rows with the original ranking function. The [sort check](../scores.test.mjs) exercises both directions for the rendered table headings. These are offline checks. No attempt was retried. Each setup had one observation per mission and the missions share integration code, so the ranks are descriptive.
