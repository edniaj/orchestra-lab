# Four Django application cases

**Control fixtures.** The counts below are test methods in source. They are neither observations nor independent research samples. All four applications are synthetic business scenarios using the actual pinned Django source tree. They exercise Django through a small app. They do not establish how a method performs on arbitrary changes across the entire framework.

| Mission | Public | Hidden | What can go wrong |
| --- | ---: | ---: | --- |
| [M1 · Order edit](M1/README.md) | 4 | 10 | An invalid inline changes an order. A confirmation escapes a rollback or goes to the wrong store. |
| [M2 · Sales report](M2/README.md) | 5 | 6 | Date boundaries, multiple related rows, tied amounts and unstable pages disagree across three views. |
| [M3 · Catalog migration](M3/README.md) | 2 | 6 | An interrupted upgrade or rollback loses identifiers or breaks the active uniqueness rule. |
| [M4 · Abandoned download](M4/README.md) | 3 | 7 | A client disconnect or iterator failure leaks a cursor. Buffering the whole file masks the streaming problem. |

The [fixture tool](fixture.py) stages an isolated application or grades one final tree. It does not launch a model, schedule the 80 assignments or supply context-window telemetry. The [orchestration runner](../runner/README.md) implements those steps under the [study protocol](../README.md). No case may contribute benchmark scores before its starter and reference are calibrated.

## Participant boundary

Use the same isolated environment for every assignment. The tool targets Python 3.12, Git and the dependencies of Django 5.2.8, including IANA time zone data. Freeze the actual environment before comparison. The source comes from the local checkout at `.benchmarks/django-5.2.8` at commit `47fe39af56ecd0ad73b9c7562511015e96b91b80`. SQLite uses temporary in-memory databases. This study makes no PostgreSQL or real deployment claim.

The `prepare` action builds a new local clone outside this project, removes its local origin, copies only the selected case's `project/` folder and optionally adds the [guided overlay](../guidance/README.md). A local commit in that disposable clone makes those files available to new worktrees. Record the resulting commit in the run manifest. Give participants access only to this workspace. Provide the owner ticket, common [delivery brief](../delivery.md), environment and only the research text selected in the [matrix](../matrix.csv).

Every lead gets the same submission scope. Read `SCENARIO.md` for the product contract. Change application code and add regression coverage under `pilotapp/`. The supplied framework, original tests, settings, service adapters, released migrations and scenario are fixed as specified for each case. Preserve the design and evidence separately. Only the submitted application is imported for grading. Reject unrelated framework or evaluator edits during independent review. The cases require no network or real production data.

## Evaluator boundary

Keep `hidden/`, `reference/`, this directory and all earlier reports out of participant workspaces. The grader creates a clean local checkout, imports the selected app, stages the hidden suite only after the public phase, and uses a separate Python process for each phase. The M3 schema phase also checks model and migration agreement. Use a disposable offline evaluator environment. A clean Git directory alone does not isolate executing code from its host.

The examples below describe local fixture development with trusted inputs in an isolated environment. Use the [runner](../runner/README.md) with `--image macos-native` for this study. The examples are for a future authorized run. Each output must be a new directory outside this repository. Replace the sample paths for the prepared environment.

```sh
python fixture.py prepare M1 --setup original --out /scratch/m1-original
python fixture.py prepare M1 --setup guided --out /scratch/m1-guided
python fixture.py grade M1 --kind starter --out /evidence/m1-starter
python fixture.py grade M1 --kind reference --out /evidence/m1-reference
python fixture.py grade M1 --kind submission --candidate /scratch/m1-original --out /evidence/m1-submission
```

First establish that the starter fails for the intended behavioral reason, then that the proposed reference passes every gate. M3 intentionally exposes some defects in visible checks. Never count an import failure, timeout or setup problem as evidence that a starter reproduces the intended defect. Inspect M2's six-query ceiling and M4's provisional allocation threshold on the target machine before freezing. No starter or reference is a scored model attempt.

Each grading directory preserves `result.json`, per-phase console logs and test evidence, and a local `checks.csv`. Results include file hashes, per-check status, elapsed time and any case-specific metrics. A skipped check or empty suite cannot yield a passing verdict. Keep the raw logs on failure. Record a blocked launch separately if the environment cannot start. The grader's phase timings exclude research, implementation and orchestration. Join these files to the [future experiment tables](../data/README.md) using the external run ID. Grade architecture, applied evidence, owner intervention and the M4 lead restart outside the application tests.
