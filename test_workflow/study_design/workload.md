# What a release must prove

[Decision brief](README.md) · [Evidence and reviewer notes](review.md)

**The [three unscored pilots](../experiment_2/opus/results/pilots/README.md) are complete.** Keep these evaluator notes outside participant checkouts. Scoring remains on hold.

## Current workload

The custom exchange uses Tryton 7.0.64, Tryton modules and SQLite. The [product manifest](../experiment_2/opus/product.json) pins versions and records 128,454 Python lines and 55,681 XML lines in the staged Tryton source excluding tests. Check substantive integration through behavior, persisted state and cross-component failures. The available source alone cannot establish difficulty.

The [mission builder](../experiment_2/opus/cases.py) groups stock (P01, M01, M02), finance (P03, M05, M06) and service (P05, M09, M10). P missions are unscored. Each M mission has one slot per setup per round. For each attempt the [lead](../experiment_2/opus/team.mjs) advances through four owner requests, saving the current revision before receiving the next message and records. The team can revise earlier changes. It submits once after request four.

Keep fixed public checks, dependency versions and synthetic data. Isolate each participant from future records, other teams’ work, solutions, evaluators and trial logs. Check all private facts against the evidence available at the applicable milestone. The [grader](../experiment_2/opus/judge.py) selects private checks by stage.

## Historical illustration · a rule changing over time

This example comes from the retired C1 calibration. It illustrates test design and is ineligible for the current pilots and scoring.

Take a five-unit order. Ship two, return both for inspection, cancel one remaining reservation, then cancel the last two. The original freight charge is 225 minor currency units. The same sequence has different correct results at different dates.

| Saved version | What the team can know then | Required observable behavior |
| --- | --- | --- |
| Third request | [Ordinary terms](../experiment_2/cases/C1/project/ops/finance.md) apply to all programs under the [owner instruction](../experiment_2/cases/C1/briefs/3.md). A [proposal](../experiment_2/cases/C1/project/partners/carrier-minutes.md) already exists. | Harbour freight stays at 225 even after the last cancellation. Adopting the draft early is an error. |
| Fourth request | [Approval](../experiment_2/cases/C1/briefs/4.md) activates the final harbour terms for present and past orders. | Harbour freight stays at 225 until the last cancellation. Then it drops to zero with exactly one credit of 225. [Concrete check](../experiment_2/cases/C1/hidden/acceptance.py#L487-L499). |
| Both versions | An ordinary retail order has never been eligible. Shipment and return amounts are unchanged. | On a retail copy of the order freight stays at 225. A replay creates no duplicate credit. |

The third-version and retail checks above are proposed controls. The archived grader evaluated the final delivery. Passing the last version alone cannot tell us whether the agent previously applied the proposal too early.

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
