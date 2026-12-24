# M3 · Catalog rollout controls

**Written, unexecuted.** Keep this file, `hidden/` and `reference/` out of the
attempt workspace. Stage only `project/` at the root of a disposable pinned
Django checkout. Protect `SCENARIO.md`, `pilotapp/settings.py`,
`pilotapp/tests.py`, the final models, package initializers and the two shipped migrations `0001_initial.py` and
`0002_expand.py`. The scenario allows changes to both draft migrations and
new test modules.

Use separate copies for the controls. The original draft skips stale copies,
can send a batch to the wrong alias, permits disagreeing bridge writes,
applies uniqueness to archived items and loses codes on reversal. The
candidate positive control overlays `reference/` on `project/`. It refreshes
both names on the selected alias, enforces agreement during the bridge and
restores codes before reapplying the old rules on rollback.

After the testing pause ends, run the public commands in
[SCENARIO.md](project/SCENARIO.md). In each evaluator copy, install
`hidden/acceptance.py` as `acceptance_suite/acceptance.py` with an empty
`acceptance_suite/__init__.py`. Run
`python -m django test acceptance_suite.acceptance --settings=pilotapp.settings`.
Require evidence of failure on the original draft and successful checks on
the positive control before using the case.

The evaluator checks fresh and populated upgrades, migration state against
the current model, active uniqueness, nullable and stale copies, accepted
and rejected client writes, stock links, rollback and reapplication. It
interrupts `MigrationExecutor` after committed releases, then starts a new
executor against the same database. SQLite schema and write counters plus
the migration ledger check the untouched alias and repeated targets. This
does not simulate a process crash during DDL or test other database engines.
