# Wave 0 · Mac calibration

24 December 2026. All eight controls produced the expected result. No model solved a mission. Wave 1 and Wave 2 require separate approval. The study has zero scored attempts.

| Synthetic application | Faulty starter | Proposed reference |
| --- | --- | --- |
| Order edits | Incorrect totals and duplicate confirmations | Passed |
| Sales reports | Wrong amounts, related-row duplication and excessive queries | Passed |
| Schema upgrade | Migration and rollback failures on nonempty catalogs | Passed |
| CSV downloads | Unreleased cursors on cancellation or failure | Passed |

The [CSV](controls.csv) includes subtest failures. Those counts are diagnostics, not independent cases. The three errors on the M3 starter occurred while exercising defective migration operations. The reference passed all 14 public and 29 hidden methods plus the schema check across the four missions.

The [raw archive](calibration.zip) includes the first macOS sandbox startup failure (controls1), the corrected calibration (controls2), the frozen version after runner and documentation changes (controls3) and a separate visible-check preflight. Use controls3 for the exact protocol fingerprints. The Mac uses Python 3.12.13 and Node 24.24.0 directly. The eight earlier Windows development runs were separate from the Mac calibration.

All [11 offline runner tests](offline.txt) passed. The [default](isolation-default.json) and [early](isolation-18500.json) preflights confirmed empty ephemeral threads with restricted tools and no inherited instructions or environments. Both stopped before starting any model turn. Live usage tracking and response behavior remain unmeasured.

The four missions calibrated concurrently, each in its own temporary checkout. Scored attempts are scheduled separately to avoid timing interference. Inside an attempt, helpers can investigate or build in parallel using private snapshots.
