# Django mission runner

**Wave 0 is the calibration step.** the owner requires separate permission before Wave 1 and again before Wave 2. Never chain these stages together. Use the Mac host directly. Leave its VM and the owner's Windows desktop alone.

[Assignments](../matrix.csv) · [Shared delivery requirements](../delivery.md) · [Case controls](../cases/README.md) · [Measurements](../data/README.md)

## What one attempt does

1. [The launcher](run.mjs) selects a matrix row, checks the calibration record and stages a fresh pinned Django checkout. The original and guided controls use the same delivery text. The guided setup includes one root map in each worker's instructions. Topic guides stay available on demand. A separate prompt changes the research method only for V1, Ryan, pstack or Dex.
2. [The transport](transport.mjs) requests an ephemeral thread per worker from a new local Codex app-server. It uses the existing ChatGPT login, a fixed model and effort, read-only isolation and restricted project tools. It leaves the default threshold unset or requests 18,500 for **every** thread. It makes no changes to global settings.
3. [The lead](team.mjs) investigates, saves the design, decides what to delegate and integrates the result. Each batch can use up to three parallel helpers. Researchers read. Builders edit private [snapshots](workspace.mjs). Direct file conflicts reject the entire merge. The lead can inspect the diff and reconcile it. New regression tests belong in `pilotapp/test_*.py`.
4. All M4 attempts and all Dex attempts replace the research lead once. The successor receives the ticket, common brief, repo and access to explicitly saved notes. It cannot see earlier transcripts, hidden checks or unshared reports. An automatic compaction is a different event.
5. The lead and helpers can request visible checks on their own snapshots. After submission, the model connection closes. The [grader](../cases/fixture.py) evaluates the integrated application on a separate checkout. No hidden feedback returns to agents. On macOS each Python check runs with a process-specific sandbox, a restricted environment, no network permission and a private temporary directory. The grader checks the app's file hashes between phases.
6. [Telemetry](telemetry.mjs) records individual usage reports, completed compactions, worker lifetimes, handoffs, direct reads, source search locations and commits of work products. A shared limit of 1.5 million reported inputs or 40,000 outputs stops the team when usage arrives. Concurrent requests can overshoot. The 30-minute attempt clock starts at ticket release, includes independent verification and marks late delivery as failed. A running local check may finish cleanup after the deadline. Setup time is separate.

## Before any future execution

Use the Mac host for this study. Use a clean, reviewed Codex profile without inherited project instructions, memory, custom hooks, external integrations or a compaction override. Check that the existing login, local CLI version and requested model support the experimental dynamic-tool interface. No profile or trust changes are made by the runner. Keep launch evidence outside this project and outside the app-server's working directory. Allow disk space for one retained checkout per assignment.

The direct Mac environment uses Node 24.24.0, a project-local Python 3.12 virtual environment, Git and the pinned Django source. Set `--image macos-native` to fingerprint the OS and Python dependencies. The [Dockerfile](Dockerfile) is a separate option for a different study. Do not mix backends in the current one.

There is no default run. The following are the arguments to `node test_workflow/runner/run.mjs` for a future authorized session.

| Mode | Required options | Scope |
| --- | --- | --- |
| Controls | `--calibrate --image ID --out NEW_DIR` | Grades each starter and proposed reference, without launching agents. |
| Single assignment | `--live --attempt B01-codex --controls CONTROL_DIR --out NEW_DIR --image ID --model MODEL --effort EFFORT` | Executes the selected assignment if the prior control record matches. |
| Wave 1 | Same live arguments with `--attempt pilot` | Runs the 20 M4 rows in matrix order and stops. |
| Wave 2 | Same live arguments with `--attempt remaining` | Runs the other 60 rows only after separate approval. |

Optional `--python` and `--codex` select executables. Supply absolute output paths with existing parents. The runner checks for a failing hidden assertion on each starter and green reference phases. Review the actual failure causes before accepting controls. Changed cases, prompts, driver, runner, map, image or matrix require matching calibration. An infrastructure failure or missing usage stops the batch. A new launch gets a new ID. Preserve the earlier record and document any replacements.

## Reading the results

The output root holds `raw_results.csv` and `comparisons.csv`. Differences are observation minus matched control for each metric. Every eligible workflow is compared to Codex without Guidance. Guided methods also get a same-setup comparison to Codex with Guidance. Missing or confounded pairs remain absent. The raw table retains failures. A missing observation is blank.

Each run ID has its own input packets, manifest, checkpoints, worker reports, patch, console evidence, `events.jsonl` and per-worker, usage, lookup and check CSVs. The largest reported request input estimates context occupancy. Total input counts repeated history and all workers. The overlap metrics use direct reads of identical file versions. Search hits remain in the journal separately. A delivered root map does not prove its contents were used.

The automated pass requires an integrated change, recorded design, a discovered passing new regression test and green grading phases. A blinded reviewer still needs to judge design adequacy, test relevance, factual support, stale facts, recovery, avoidable rereads and the earliest mistake using the [rubric](../README.md#how-to-judge-context-quality). The runner leaves those judgments blank. Keep proof of task completion separate from judgments about context quality.
