# Observations for the large-repository study

**No observations yet.** The CSVs contain field names only. The [runner](../runner/README.md) writes per-launch files outside the repository. It leaves reviewer-scored facts blank. The [matrix](../matrix.csv) holds the planned assignments separately. The earlier [historical data pack](../../workflow/pilot/django/exports/historical-csv.zip) and [original per-submission CSV](../../workflow/pilot/django/outcomes.csv) are from a different experiment.

## Record the evidence once

For a future authorized run, give each launch a unique `run_id` linked to the matrix's `attempt_id`. Preserve an interrupted attempt even if a replacement is approved later. Do not prefill unlaunched rows with zeroes. Store each launch in its own evaluator-only directory, outside the participant workspace.

- `manifest.json` records the matrix row, UTC start, pinned revisions, model, CLI, reasoning setting, compaction threshold, hardware, dependencies, seed, budgets, allowed tools and hashes for fixtures, ticket, delivery brief, research text, map, active instructions, visible suite and hidden grader. Preserve the exact participant-facing inputs. Keep secrets out.
- `events.jsonl` is append-only. Record UTC and monotonic elapsed time, worker, parent, event number, stage, type, status and measured payload. Include assignments, tool calls, usage, compactions, checkpoints, attempted checks, waits, integration, restarts and failures. Flush during the run so a timeout retains its partial trace. Do not capture private reasoning, credentials or unrelated personal data.
- Keep the actual design note, handoffs, patch, visible check output, independent grades and a versioned review rubric with their revisions. Preserve superseded evidence and explanations of exclusions. A later analysis should be possible without rerunning models.
- Derive the following CSVs from those records. Use UTF-8, quote CSV fields correctly and keep unavailable measurements blank. Use zero only for an observed zero. Report lost telemetry in the manifest.

| CSV | Row and interpretation |
| --- | --- |
| [raw_results.csv](raw_results.csv) | One row per launch, including blocked runs and failures. Link primary and same-setup comparisons by attempt ID. Use the matrix for other pairings. |
| [workers.csv](workers.csv) | One physical session per row, including replacement leads. Retain ancestry, time, capacity, usage and completed compactions. |
| [usage_events.csv](usage_events.csv) | Individual usage reports and compaction events per worker. Preserve marker events. Record per-request deltas for tokens, never sum cumulative readings. |
| [source_calls.csv](source_calls.csv) | One tool lookup with source identity and range, including missing and empty results. Preserve sanitized arguments and distinguish necessary rechecks. |
| [checks.csv](checks.csv) | One check execution per revision. Distinguish initial reproduction, developer regressions, integrated verification and independent grading. Include failed, blocked and skipped checks. |
| [facts.csv](facts.csv) | One rubric fact per decision and reviewer. Grade discovery, transfer, correct application and recovery against evidence independently. |

## Interpreting the measurements

Times to first patch and submission are offsets from ticket release. Verification time is the independent evaluation duration. Wall time ends at the independent verdict or terminal failure. Worker time sums individual durations, so it can exceed wall time. Record queue delay separately.

The main peak is the largest reported request input across lead sessions. Pair it with that session's capacity. The helper peak is the largest individual helper request. A handoff starts a separate session. Team input and output sum usage across all workers, including retries. Cached input is part of input. Preserve missing peaks when telemetry is incomplete.

Count repeated source lines at the same revision, then annotate why they were reread. A relevant recheck may be essential. Grade architecture and regression evidence consistently for both Codex controls and all four research variants. Report missing evidence separately from a demonstrated behavioral failure. See the [scorecard](../README.md#scorecard) for the primary outcome and secondary comparisons.
