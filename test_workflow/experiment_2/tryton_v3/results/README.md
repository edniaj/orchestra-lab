# Tryton and Django · 24 December 2026

**All three setups passed all three missions after uniform regrading.** Plain Codex and V1 each caught 27 of 37 seeded defects. Codex with the map caught 19 and used the least team input. V1 used 9.9% less team input than plain Codex while averaging a slightly larger peak lead window. With only one attempt per setup per mission there is no established winner.

[Interactive scorecard and context chart](reviewed.html) · [Setup totals](scorecard_by_setup.csv) · [All nine attempts](scorecard.csv) · [Original raw CSV](raw_results.csv) · [Evidence archive](evidence.zip) · [Protocol](../README.md)

| Setup | Average lead peak | Team input | Uncached subset | Output | Helpers | Mean elapsed | Defects caught | Verified |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain Codex | 14.51% | 8,706,407 | 298,969 | 57,392 | 15 | 16m 24s | 27/37 | 3/3 |
| Codex + map | 14.12% | 6,666,772 | 140,510 | 34,804 | 3 | 13m 41s | 19/37 | 3/3 |
| V1 without map | 15.20% | 7,844,013 | 168,488 | 39,243 | 4 | 14m 00s | 27/37 | 3/3 |

Each team faced the same 10 supplied examples and 65 hidden checks across its three missions. All passed. The participant's own regression tests were separately challenged against known defects. Their coverage is a diagnostic. A single genuine detection is enough for that part of the delivery score.

| Mission | Setup | Lead peak | Window | Team input | Output | Hidden checks | Defects caught | Verified |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock | Plain Codex | 37,033 | 14.33% | 2,800,673 | 26,834 | 23/23 | 10/12 | Yes |
| Stock | Codex + map | 32,320 | 12.51% | 1,648,084 | 11,269 | 23/23 | 8/12 | Yes |
| Stock | V1 | 46,696 | 18.07% | 3,274,258 | 15,787 | 23/23 | 11/12 | Yes |
| Sales | Plain Codex | 34,616 | 13.40% | 2,900,113 | 16,614 | 21/21 | 8/13 | Yes |
| Sales | Codex + map | 35,445 | 13.72% | 2,095,614 | 10,140 | 21/21 | 7/13 | Yes |
| Sales | V1 | 39,306 | 15.21% | 2,876,365 | 15,433 | 21/21 | 9/13 | Yes |
| Billing | Plain Codex | 40,822 | 15.80% | 3,005,621 | 13,944 | 21/21 | 9/12 | Yes |
| Billing | Codex + map | 41,667 | 16.13% | 2,923,074 | 13,395 | 21/21 | 4/12 | Yes |
| Billing | V1 | 31,803 | 12.31% | 1,693,390 | 8,023 | 21/21 | 7/12 | Yes |

## Why the original report shows 8/9

The [original grader](report.md) omitted importable public test modules after all participant work had ended on the affected attempts. This changed detection on four submissions. We preserved the original grades, verified the archived hashes, and replayed all nine unchanged suites against the starter, two correct versions and all applicable faults with the supplied modules restored. All 138 offline checks used the same isolated runner. No new participant turns or code changes occurred. See [incident review](../fixture-incident.md) and [before and after](fixture_audit/comparison.csv).

Only the sales result for Codex with the map changed from fail to pass. Its authored amendment test passed both correct implementations and caught a seeded implementation retaining a proposed price of 100 instead of 8.50. Every credited defect across all nine suites had an authored assertion. None relied solely on inherited tests. The original [per-attempt chart](window.html), report, pairs, comparisons and raw tables retain their original verdicts. Use the reviewed scorecard above for corrected results.

## What changed with a map

The [index](../application-map.md) lists framework components and paths. Only B got it automatically as the project's AGENTS.md. This gives the team an initial map and leaves the choice of deeper reading to each worker. [V1](../../../research/v1.md) had its research instructions and no map. All three received identical owner records and [delivery requirements](../../../study_design/delivery.md).

B used less team input than A on all three missions. The differences were 41.2% on stock, 27.7% on sales and 2.7% on billing. B's lead input totaled **6.19M** versus A's **6.16M**. The difference came from helper input, **0.47M** versus **2.54M**. A's stock lead launched eleven helpers in batches. This sample cannot establish that the map caused the difference in delegation.

C used 9.9% less team input than A overall. That result depends on billing, where C used 43.7% less. On sales it used 0.8% less, and on stock 16.9% more. C's lead received 15.0% more cumulative input than A's lead. C saved 12 notes, four per mission. A and B saved none. The experiment did not isolate the benefit of those notes.

## How much of the context window was used

The [call chart](reviewed.html) shows the lead's largest input on any one call divided by its reported capacity. The average is the mean of the three mission peaks. Team input adds each lead and helper call, including repeated history and the cached tokens within it. A cached token still forms part of a call's context. Uncached input is team input minus its reported cached subset. No token count here measures billing or unique information.

The earlier [fresh pilots](../../opus/results/pilots-v2/README.md) peaked at 7.68%. In this block plain Codex peaked at 15.80% and the highest single lead input was V1 on stock at 46,696 of 258,400 tokens, or 18.07%. **Zero compactions** were recorded across the 31 sessions. The measurements support a comparison of delegation and input volume under moderate load. Recovery after compaction, early compaction and large-window performance remain untested here.

## What the teams actually found

- Every team directly opened all eight owner records during their corresponding release stages. The [exposure data](exposures.csv) establish which files were seen, without measuring comprehension.
- Each submission changed three to six Tryton modules, the Django JSON Lines reader and the desk receiver. All edited application modules were loaded in the validation processes. The two framework trees shared a virtual checkout. These were isolated integration tests, with no live service traffic or full upstream test suite.
- The [saved revisions](stages.csv) reveal two distinct early misses from B. On stock it mishandled equal-date lots in different bins through requests 1–3. On sales a discount handler returned a value where the framework required none through requests 2–3. It fixed both by the final submission without receiving private feedback. Both records had already been opened. A and C passed all their early snapshots. Repeated checks on successive revisions are dependent.
- Both [masked reviewers](review.md) accepted every handoff and identified substantive new assertions. The evidence for a specific business rule's source was weaker. None of the nine reports named the exact closing record. No penalty was specified for that omission.

## Scope and limits

One first attempt per workflow per mission. All nine started together, using the same model, medium reasoning, default compaction and up to three simultaneous helpers per lead. All 36 requests and 1,512 measured calls are accounted for. No model was given another attempt. Submission time includes visible checks. Elapsed time also includes queued verification, which shared eight local slots. Time has zero weight.

The block was selected before any outcomes were available. These are descriptive results on three tasks. The map and V1 were never combined here. V1.5, Ryan, pstack and Dex belong to a separate comparison. Mixing those scores from an earlier workload would confound the comparison.
