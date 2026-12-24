# Tryton and Django delivery comparison · original grader

The original regression replay omitted importable public modules. Keep this record for audit. See the [uniform regrade](fixture_audit/comparison.csv) and [reviewed scorecard](scorecard.csv).

**8 of 9 first launches passed full automated verification.** 1 failed and 0 await review.

Each setup attempted stock, sales and project work once with medium reasoning and default compaction. A pass requires the final public and private checks and a regression test that detects a defect. Earlier snapshots describe progress. Time has zero ranking and tie-breaking weight.

[Lead context by call](window.html) · [Raw attempts](raw_results.csv) · [Evidence archive](evidence.zip) · [Module loading](modules.csv) · [Changes](changes.csv)

## Verified deliveries

| Setup | First passes / starts | Valid outcomes | Starter rule passes | Verified under revised rule |
| --- | ---: | ---: | ---: | ---: |
| A · Plain Codex | 3 / 3 | 3 | 3 | 3 |
| B · Codex with map | 2 / 3 | 3 | 2 | 2 |
| C · V1 without map | 3 / 3 | 3 | 3 | 3 |

The revised rule accepts a starter assertion or an assertion on a seeded fault after the same test passed both correct controls. [Test results](regression_scores.csv) · [Seeded faults](mutants.csv)

## Matched against plain Codex

| Mission | A | B | B vs A | C | C vs A |
| --- | --- | --- | --- | --- | --- |
| P01 · Stock | pass | pass | tie | pass | tie |
| P03 · Sales | pass | fail | loss | pass | tie |
| P05 · Project | pass | pass | tie | pass | tie |

A win means the alternative alone passed. A tie means both passed or both failed. Three missions with one attempt each support descriptive comparisons only. Incomplete comparisons are inconclusive. [Pair differences](pairs.csv) · [Aggregate comparisons](comparisons.csv)

## Work across valid attempts

| Setup | Mean lead peak | Mean window | Lead input | Helper input | Team input | Cached | Output | Tokens per pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 37,490.33 | 14.51% | 6,164,600 | 2,541,807 | 8,706,407 | 8,407,438 | 57,392 | 2,921,266.33 |
| B | 36,477.33 | 14.12% | 6,194,890 | 471,882 | 6,666,772 | 6,526,262 | 34,804 | 3,350,788.00 |
| C | 39,268.33 | 15.20% | 7,088,208 | 755,805 | 7,844,013 | 7,675,525 | 39,243 | 2,627,752.00 |

Team input includes cached tokens and repeated history. Tokens per pass include inputs and outputs on valid failures. Missing readings and zero-delivery ratios remain unknown.

## Attempts

| Slot | Peak | Window | Input | Output | Elapsed seconds | Visible | Hidden | Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| P01-1-A | 37,033 | 14.33% | 2,800,673 | 26,834 | 1,265.97 | 39 / 39 | 23 / 23 | pass |
| P01-1-B | 32,320 | 12.51% | 1,648,084 | 11,269 | 852.32 | 18 / 18 | 23 / 23 | pass |
| P01-1-C | 46,696 | 18.07% | 3,274,258 | 15,787 | 1,052.34 | 19 / 19 | 23 / 23 | pass |
| P03-1-A | 34,616 | 13.40% | 2,900,113 | 16,614 | 850.88 | 15 / 15 | 21 / 21 | pass |
| P03-1-B | 35,445 | 13.72% | 2,095,614 | 10,140 | 691.17 | 11 / 11 | 21 / 21 | fail |
| P03-1-C | 39,306 | 15.21% | 2,876,365 | 15,433 | 833.26 | 17 / 17 | 21 / 21 | pass |
| P05-1-A | 40,822 | 15.80% | 3,005,621 | 13,944 | 834.93 | 7 / 7 | 21 / 21 | pass |
| P05-1-B | 41,667 | 16.12% | 2,923,074 | 13,395 | 919.83 | 8 / 8 | 21 / 21 | pass |
| P05-1-C | 31,803 | 12.31% | 1,693,390 | 8,023 | 635.21 | 7 / 7 | 21 / 21 | pass |

Elapsed seconds run through verification or termination. A direct read records exposure. Source support and handoff quality require separate review. [Stage checks](stages.csv) · [Rule observations](rule_observations.csv) · [Source exposure](exposures.csv)
