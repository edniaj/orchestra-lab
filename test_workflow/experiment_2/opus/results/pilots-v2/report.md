# Study 1 · Exploratory analysis

Stop. Revisit difficulty and use new pilots. No launch is authorized by this report.

Results are descriptive only. This study has no adoption threshold or stress-study trigger.

| Stage | Valid outcomes / slots | Plain passes | Total passes |
| --- | --- | --- | --- |
| Pilot | 3 / 3 | 3 | 3 |
| Round one | 0 / 18 | 0 | 0 |
| Round two | 0 / 18 | 0 | 0 |

Only one or two pilot passes meet the difficulty criterion. Once round one has 18 valid outcomes, stop at six plain passes or at most one total pass.

## Scored delivery

A is plain Codex. B adds the application map. C uses V1 without a map. All use medium effort and default compaction. Pilots are excluded.

| Arm | First passes / launches | Passes / valid | Failed | Infra events | Never started | Pass bounds / 12 |
| --- | --- | --- | --- | --- | --- | --- |
| A | 0 / 0 | 0 / 0 | 0 | 0 | 12 | 0–12 |
| B | 0 / 0 | 0 / 0 | 0 | 0 | 12 | 0–12 |
| C | 0 / 0 | 0 / 0 | 0 | 0 | 12 | 0–12 |

Bounds fill every unresolved slot with failure, then success. These are hypothetical extremes. First launches include invalid infrastructure attempts. Valid outcomes use approved replacements.

## Mission comparisons

| Contrast | Valid attempt pairs / 12 | Wins | Losses | Ties | Wins range | Losses range | Lower mean peak / observed missions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B vs A | 0 | 0 | 0 | 0 | 0–6 | 0–6 | 0 / 0 |
| C vs A | 0 | 0 | 0 | 0 | 0–6 | 0–6 | 0 / 0 |

Each completed mission compares pass counts over two attempts per arm. Lower mean peak compares each arm's two lead token peaks with the plain mean. Ranges assign missing outcomes against and then in favor of the alternative. Incomplete comparisons are inconclusive. Ties do not demonstrate equivalence.

## Work and verification

| Arm | Mean lead peak | Lead input | Helper input | Team input | Cached | Output | Team tokens / pass | Mean verified s | Mean failed s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
| B | unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
| C | unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

Work includes valid failures and repeated history. Cached input is already included. Time has zero decision weight. Jointly successful pairs form a selected subset in comparisons.csv.

## Fact review

| Arm | Valid runs with reviewed facts | Supported / observed | Applied / observed | Reviewer agreement / observed | Probable unblinding / observed |
| --- | --- | --- | --- | --- | --- |
| A | 0 | unknown | unknown | unknown | unknown |
| B | 0 | unknown | unknown | unknown | unknown |
| C | 0 | unknown | unknown | unknown | unknown |

## Natural compaction

Unknown. No scored A attempt has compaction telemetry.

## Automated checks by attempt

Manual evidence and regression review remain open. Delivery uses the final revision. Counts show passes / checks. Starter failures count assertion failures only. Missing suites are unknown. See check_counts.csv for stage totals and raw_results.csv for archive warnings.

| Slot | Runner | Outcome | Requests | Public | Private | Starter failures | Warnings |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P06-0-A | verified | pass | 4 | 11 / 11 | 21 / 21 | 0 | 0 |
| P02-0-A | verified | pass | 4 | 12 / 12 | 23 / 23 | 0 | 0 |
| P04-0-A | verified | pass | 4 | 16 / 16 | 19 / 19 | 10 | 0 |

## Work by attempt

| Slot | Lead peak | Window used | Lead input | Helper input | Team input | Team output | Seconds | Worker invocations | Peak workers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P06-0-A | 13652 | 5.28% | 320632 | 0 | 320632 | 6934 | 207.219 | 1 | 1 |
| P02-0-A | 19603 | 7.59% | 518908 | 0 | 518908 | 9992 | 268.314 | 1 | 1 |
| P04-0-A | 19839 | 7.68% | 541961 | 0 | 541961 | 8043 | 246.866 | 1 | 1 |
