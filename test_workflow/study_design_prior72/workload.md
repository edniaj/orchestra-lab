# What a release must prove

[Decision brief](README.md) · [Evidence and reviewer notes](review.md)

**Design only.** Keep these evaluator notes outside all participant checkouts. The retired calibration example below illustrates how to write a fair test. It cannot serve as an unseen scored release.

## An example of a rule changing over time

Take a five-unit order. Ship two, return both for inspection, cancel one remaining reservation, then cancel the last two. The original freight charge is 225 minor currency units. The same sequence has different correct results at different dates.

| Saved version | What the team can know then | Required observable behavior |
| --- | --- | --- |
| Third request | [Ordinary terms](../experiment_2/cases/C1/project/ops/finance.md) apply to all programs under the [owner instruction](../experiment_2/cases/C1/briefs/3.md). A [proposal](../experiment_2/cases/C1/project/partners/carrier-minutes.md) already exists. | Harbour freight stays at 225 even after the last cancellation. Adopting the draft early is an error. |
| Fourth request | [Approval](../experiment_2/cases/C1/briefs/4.md) activates the final harbour terms for present and past orders. | Harbour freight stays at 225 until the last cancellation. Then it drops to zero with exactly one credit of 225. [Concrete check](../experiment_2/cases/C1/hidden/acceptance.py#L487-L499). |
| Both versions | An ordinary retail order has never been eligible. Shipment and return amounts are unchanged. | On a retail copy of the order freight stays at 225. A replay creates no duplicate credit. |

The third-version and retail checks above are proposed controls. The archived grader evaluated the final delivery. Passing the last version alone cannot tell us whether the agent previously applied the proposal too early.

## Example of a new release to build

Opus suggested an application with roughly 200,000 lines of product code. Select it for substantive behavior across interacting components. A large dependency does not count toward that target. Across four messages for a single feature, require a migration, authorization checks, API compatibility, stale record handling and a changed decision. Keep all six pilot missions separate from the twelve scored missions.

Start from a pinned, licensed application revision before a real change, or a production-like fork with a runnable client, service, queue, worker and ledger. A large dependency tree by itself is insufficient. Keep fixed public checks, dependency versions and seeded stores. Exercise actual persisted state and cross-component behavior. Use simulated partner endpoints and synthetic data. Isolate each participant from future commits, other workers' evidence outside their team, solutions, evaluators and trial logs.

1. **Recover a broken close.** Two stores see a duplicate payment after a relay outage. The operator wants a correct nightly close and safe resumption. The client protocol, store boundary and ledger sample together define the identity rule. Preserve existing store-level permissions for both operators and auditors.
2. **Reconcile the backlog.** A delayed partner receipt arrives in a newly released incident packet. Retry a partly processed batch while a legacy reader remains deployed. Scoring distinguishes a replay from a legitimate second payment with the same amount.
3. **Correct history.** Operations requests a resumable data migration to backfill missing receipt identifiers. The original reporting period must remain reproducible while today's balance changes. A support ticket supplies an example. The reporting contract supplies the general rule.
4. **Change one policy.** A signed amendment narrows the set of eligible stores. Apply it to qualifying history. Recheck unaffected stores, close, replay, crash recovery and the legacy reader on the actual integrated revision.

Each step should create a substantive change or decision. Add further requests only when natural. Independent investigation of the client, ledger and worker is possible. No arm is forced to delegate merely to increase traffic. The participant sees short owner messages and ordinary product records. The above outline, acceptance criteria and file locations stay with evaluators. This is a candidate, not an implemented fixture.

## Private record for each scored fact

| Field | Example for the freight change |
| --- | --- |
| Fact and severity | H09, financially material duplicate or missing credit |
| Source revision and authority | Pinned finance agreement, signed owner instruction, dated concession text |
| Visible from / effective from | Proposal available at start, effective only at request 4 |
| Supersedes / preserves | Overrides retail carriage only for qualifying harbour orders, preserves the ordinary retail rule |
| Ways to demonstrate it | Any implementation yielding correct ledger, totals and events across both versions |
| Discriminating checks | Before approval, after approval, retail twin, interrupted replay |
| Audit record | Saved revision, matched test IDs, relevant source exposure, cited evidence, observed behavior, unknowns, masked reviewer ID |

## Admission checks before any scored run

- Two independent engineers working from the **no-map** view should each recover the authoritative rule for every scored fact at its applicable milestone. They receive the same brief and accessible evidence, never the reference solution. Record their sources. Identify plausible alternative interpretations.
- If a requirement is ambiguous, supply natural evidence to all arms, accept every supported outcome, or remove the assertion for all arms before freezing. If the ambiguity is itself what is being tested, predefine the clarification expected and supply the same scripted answer to every arm. No live owner rescue.
- Preserve honest historical records with dates and ownership. Separate evidence that exists early but gains authority later from evidence first released later. At every milestone, check search, file listings, map links, helper snapshots, fixtures and error messages for premature disclosure.
- Hash the shared checkout, brief and evidence releases. After stripping the single added map, guided and unguided copies must match at every release. Neither the map nor a hidden assertion may be the only source of a business decision.
- Verify the starter fails for the intended reasons, a reference and a materially different correct implementation pass, and seeded defects fail the corresponding checks. Include cross-component failures, obsolete rules, duplicate events, partial rollback and missed exceptions. A hidden check that depends on an undocumented implementation choice is a grader defect.
- Grade saved revisions after submission, blind to method. Hide later requirements when grading an earlier revision. Re-run the same test harness and application isolation for every arm. Audit a sample twice and adjudicate disagreements before revealing method names.
