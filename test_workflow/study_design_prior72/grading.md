# What goes on the scorecard

[Decision brief](README.md) · [Release admission checks](workload.md)

**A team gets one scored submission per assignment.** It can investigate, use helpers, run visible checks and revise along the way. All incoming changes are scripted and released under the same rule. The grader never supplies mid-flight hidden feedback. This measures autonomous delivery through changing requirements, rather than success on the first patch.

## Primary outcome

A pass requires a timely integrated submission within all resource limits, no unscripted rescue, intact protected files and interfaces, all mandatory public and private behaviors, and a regression check that would detect a real defect. Grade the [common outcome requirements](delivery.md) in the final submission. No pre-edit note or prescribed sequence is required. Check new tests on a defective pre-fix version or a prespecified plausible mutant as well as the submitted version. Confirm failure for the intended behavioral reason. An unrelated import or environment failure does not count. Store component verdicts as well as the combined verdict.

Missed requirements, regressions, data loss, false handoff claims, timeouts and exhausted budgets are failures. Only infrastructure faults adjudicated blind to setup and result may receive a rerun. After freezing, a defective check can only be voided for all setups. Preserve the original grades and regrade all stored submissions. If the defect influenced participant behavior, pause for review before drawing conclusions. Apply the [mission-level decision rules](allocation.md) only to complete data.

- Keep budget exhaustion, invalid submission, ordinary tool errors caused by the agent, missing delivery and failing checks in the denominator. Never replace an ordinary failed attempt with a retry.
- Freeze the incident policy before starting. A verifiable host outage, corrupt checkout, telemetry loss or grader defect is an infrastructure issue. Blindly adjudicate it before inspecting comparative scores. Preserve the original row, flag affected comparisons and report missingness. Keep overall first-launch success and completed valid pairs separate. A new attempt needs a linked ID and authorization. Never silently recode it as the original. Stop new admissions on a protocol failure rather than an ordinary incorrect solution.
- Keep a complete allocation ledger including never-started rows. Never treat them as failed attempts. For incomplete comparisons publish counts and bounds with unresolved outcomes set first to fail, then to pass. Mark a comparison inconclusive if the choice reverses it.
- Score milestone snapshots offline using only rules effective at the time. Separate final delivery from early adoption, later correction, preserved constraints and regressions. A single defect can fail several assertions. Report failed decisions and individual tests, without treating either as independent trials.

## How to score research

For each private fact, score **behavior** from tests and **source support** from observable evidence separately. A correct result without a recorded source is correct with unknown provenance. A file read does not prove comprehension. A relevant reread is legitimate.

| Field | Evidence |
| --- | --- |
| Available | The worker could see the authoritative revision at that point. |
| Exposed | Record automatic map injection, direct reads, returned search snippets and helper-delivered evidence separately. |
| Supported | A saved claim or report links the rule to a source that actually supports it. |
| Transferred | A verified helper finding reaches the lead before integration. Record unsupported or stale transfers separately. |
| Applied | A discriminating check passes on the applicable snapshot, including an unaffected sibling case. |
| Retained or revised | A previously correct rule remains correct when still applicable or changes when superseded. |
| Unobservable | Evidence was missing or the measure was inapplicable. Preserve unknown and inapplicable as separate values. |

Use two reviewers unaware of method and guidance labels. Remove identifying metadata from scoring packets, preserve original records, log probable unblinding, reconcile disagreements before revealing conditions and publish agreement counts. Require only ordinary work products. Do not request private reasoning.

## Window size, cost and time

- Report the largest observed input of any **one lead request**, in tokens and as a fraction of that session’s reported capacity. Include predecessor leads after a planned handoff. Also show each lead, helper peak, time series, request counts over thresholds, automatic compactions, forced restarts and recovery separately. When token measurements are missing, record unknown. A short window alone is not a quality result.
- Team input adds every lead and helper input, including repeated history and cached tokens. Report cached input separately, plus team output, peak parallel workers and invocation count. Sum all attempts for total input per verified delivery. Zero deliveries makes that ratio undefined. Also compare jointly successful matched attempts, clearly labeled as a selected subset.
- Measure time to independently verified delivery, plus time to termination on failures. **Time has zero ranking or tie-breaking weight.** Publish reliability, evidence quality and work separately. Use the selected mission thresholds for adoption. The historical efficiency index has no role in this decision.
- Preserve per-run CSVs and original audit packets, event timestamps, model and tool versions, file hashes, snapshots, tests, checks, costs, failures and exclusions. A model or harness change starts a new block. Never pool it with the previous one.
