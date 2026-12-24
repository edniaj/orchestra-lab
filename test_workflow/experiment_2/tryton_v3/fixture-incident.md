# Importable public modules in regression checks

## Incident

The [visible suite](harness.py#L138) stages the public tests, including their reusable classes and data. The delivery agreement protects these files from edits and allows the project to be used. A team can legally import a public fixture. The original test-only replay supplied an empty public package. That changed the environment for tests using those imports and could produce a loader error before a single assertion ran.

The [runner](run.mjs#L116) closes the client before starting the final grading sequence. No participant could see the private replay or correct their submission after it. Visible checks still included the public modules. Completion time includes the original queue and grading work. It cannot estimate how long the same live run would have taken with the modules restored.

## Decision

Two source reviews confirmed an infrastructure defect. One review was independent of both assignment and outcomes and covered the proposed replay code. The lead saw an affected result before initiating these reviews. The [incident policy](../../study_design/grading.md) calls for retaining the original evidence and treating all submissions consistently. No participant gets another attempt.

The [offline audit](fixture_audit.py) requires the full block. It checks archive hashes, the frozen protocol, participant test fingerprints and the set of passing tests. It stages the same visible modules on the starter, both correct implementations and every seeded defect for every submission. The [unchanged driver](../opus/check_driver.py#L28) selects the submitted exchange suites. It never separately discovers the public suite under this mode. An inherited method can still appear under a new ID. The audit lists IDs outside the methods declared on submitted classes and counts detections from authored methods separately.

An import error earns no credit. The [frozen rule](grade.py#L26) still requires a test that passed on the submission and failed by assertion on the original starter, or one that passed on both correct controls and failed by assertion on at least one seeded defect. Functional checks and submission eligibility stay fixed. A private behavior failure still fails the attempt even if the test replay changes. Review the failure reason and authored assertion before accepting a changed verdict.

## Evidence

- [Original checks](results/checks.csv) and [recorded grades](results/regression_scores.csv) stay separate from [uniform replay](results/fixture_audit/comparison.csv). In the original export, `original_status` is the hypothetical starter-only rule and `corrected_status` is the rule the runner actually used. Neither represents the public-module repair.
- [Replay records](results/fixture_audit/) contain the supplied file hashes, checks, assertion IDs and logs. The frozen harness is retained for reproducibility. Use this audit in any reproduction of this block. Future protocols should include importable fixtures and an admission control for this case before launch.
- [First attempts with both grades](results/scorecard.csv) and [reviewed chart](results/reviewed.html) retain the original measured tokens, sessions and time. No offline regrading work counts toward a participant's usage.
