# Second grader and fresh pilots · 24 December 2026

**Final status · [3/3 automated pilot passes](results/pilots-v2/README.md).** The frozen rule stopped the comparison. Two of three handoffs met all review criteria. See the [context chart](results/pilots-v2/window.html) and [attempt CSV](results/pilots-v2/raw_results.csv). No scored launch occurred.

**Scope.** the owner authorized fixing the regression measurement and proceeding in parallel on the PC. After reviewing the original three pilots, he accepted a fresh three and an eligible first round of 18. These 21 slots plus the original three total at most 24 attempts. A full second round would bring the total to 42 and exceeds the selected ceiling of 39. No partial repeat, automatic retry or additional workflow is included. The [original allocation](../../study_design/allocation.md) still governs the gates. The historical schedule labels predate authorization.

## Reason for revision

The original P05 tests could not reach the target behavior on a starter that lacked the new methods. The [unchanged original grade](results/pilots/README.md) was 2/3. The [offline replays](results/pilots/replay-v2/) preserve the exact submissions and all three meet the revised criterion. The corrected 3/3 prompted a fresh difficulty check. No earlier result is included in the new comparison.

The [revised grader](regression_v2.py) checks every participant's new tests against the starter, two existing correct controls and all preselected faulty variants. The submitted product must still pass every supplied and private behavior check. At least one new test must pass on the submission and fail by assertion on the defective starter, or must pass on the submission and both correct controls and fail by assertion on a seeded defect. Match by full test ID. Exceptions, skips and missing tests confer no credit. Preserve both detection paths. Review the actual failure reason. The participant never sees private results.

## Fresh cases and comparison

The [loader](study_v2.py) replaces the three retired pilot slots in their domain order. Each pilot uses plain Codex with no added map, medium reasoning and default compaction. Pilot IDs, submitted code and outputs remain separate.

| Pilot | New work | Controlling records |
| --- | --- | --- |
| P02 | Global cable cutting, frozen allocations, holds and signed remnant policy | Worksheet, dispatch tie ruling, quarantine notice, scanner contract, work orders and purchasing agreement |
| P04 | Capped cooperative allocations, out-of-order draws, voids and historical restatement | Counter rules, relay, feed, incident, recovery extract and ratified amendment |
| P06 | Equipment allocation, transfers with audit history and destination-specific scheduling | Client terminal contract, workshop rules, routing correction, record slips and regional agreement |

Two independent readers reconstructed these rules from the no-map participant views over the four releases. They flagged ambiguity in the ready label, repeated higher editions and shared-reel ties for P02, and the response to lost posting rights and format of archive records for P04. P02 clarifies those points. All three finance cases now state that delivery raises PermissionError and preserves the waiting job, and that archive entries use decoded text. The P06 page contract restricts the limit to nonnegative values. Treat inputs outside declared bounds as unspecified.

Only a 1/3 or 2/3 valid pilot result qualifies for the first round. Stop for a workload review on 0/3 or 3/3. The new pilots were designed to increase difficulty, so a pilot pass rate cannot estimate the difficulty of the six earlier comparison cases. There is no occupancy threshold. Do not infer compaction effects without actual compactions.

Use the fixed [scored order](../../study_design/layout.csv), repeat 1 only. Compare the map and V1 separately against plain Codex. Each mission is matched across the three setups, with up to six teams in flight, eight locked local grading slots and up to three helpers per team. Keep time descriptive. A single round cannot answer the two-repeat adoption question. The [versioned runner](run_v2.mjs) has no second-round command. An all-pass plain arm or at most one total pass ends the study even if a larger budget later becomes available.

## Reproduction

The complete [offline receipts](audit/v2/) bind each fixture to its reference, alternate solution and all known defects. Run the following offline from this directory with the staged environment. Do not regenerate receipts while a block is active.

```powershell
$python = '../../../.benchmarks/opus-env/Scripts/python.exe'
& $python -B -m unittest decisions_test report_test regression_v2_test
node --test team.test.mjs
node run_v2.mjs --verify
```

Verification uses synthetic leads in the pilot and all three comparison setups. It rejects a vacuous test. Starting a real session requires a distinct command, an unchanged receipt and an eligible stage. Read current results from the versioned evidence folder under the configured local app data directory, orchestra-2412/opus-half-v2. Leave the original pilot folder unchanged.
