# Study 1 · Exploratory analysis

The [three pilots](results/pilots/README.md) finished under the [selected design](../../study_design/README.md). Scoring remains on hold. This module reads records offline. It cannot launch pilots, replacements or scoring. Run `py -3.12 -B -m unittest -v decisions_test` in this directory to exercise synthetic data. For an existing evaluator archive, `py -3.12 -B decisions.py records.jsonl fresh-report` creates a new directory. Retain the original evidence separately.

## Inputs and gates

`decisions.analyze(records)` and `decisions.export(records, output_dir)` return the same summary. Supply a JSON object per launch, in stage order. Within each stage the launch order may vary. The [pilot plan](../../study_design/pilots.csv) and [scored plan](../../study_design/layout.csv) supply all 39 slots and their order. Keep the retired calibration, other builds and later studies separate.

| Input field | Meaning |
| --- | --- |
| `slot_id`, `run_id`, `block_id` | Planning slot, unique launch, and pinned study revision including model and harness. All are required. The caller verifies manifests before creating these records. |
| `status` | Use `pass` for verified delivery, `fail` for ordinary failures including timeout or no submission, `pending` for unresolved launches and `infra` for invalid infrastructure events. Omit never-started slots. |
| `blind_review`, `retry_of`, `authorized` | A replacement requires an immediately preceding infrastructure event for that slot with `blind_review: true`. The new record needs the prior run ID in `retry_of`, a fresh run ID and `authorized: true`. Keep the review and approval evidence. |
| `lead_peak`, `lead_capacity`, `helper_peak` | Maximum single lead request in tokens across all leads, capacity of that request, maximum single helper request. |
| `lead_input`, `helper_input`, `team_output`, `cached_input` | Cumulative tokens over all sessions, including repeated input. Cached input is a subset. Record zero helper input only if observed. |
| `elapsed_s`, `auto_compactions`, `restarts`, `handoffs`, `peak_workers`, `invocations` | Seconds through independent verdict or terminal failure. Automatic compactions exclude planned restarts. |
| `reason`, `evidence`, `raw_path` | Failure or exclusion reason, review information and pointer to the original evidence. |
| `workers`, `usage_events`, `source_calls`, `checks`, `facts` | Optional lists of objects for [detailed CSVs](../../data/README.md). Keep individual events and milestone verdicts with their applicable revisions. Use one reconciled row per fact and revision, linking the two masked reviews. Boolean `supported`, `applied`, `reviewers_agree` and `probable_unblinding` feed separate observed counts. Mark unknown values null and inapplicable fields explicitly as `inapplicable`. |

Missing metrics are null or absent. CSV blanks denote unknowns. Summary counts with suffix `_n` give coverage. Totals and means require observations for every included valid outcome. Unknowns stay out of evidence denominators. Evidence quality, counts of tests, time and occupancy percentages have no decision weight.

`stage` is `pilot`, `round1` or `round2` while that stage is incomplete. `remaining` lists unstarted slots in that stage. All other stages return an empty list. `review` flags unresolved incidents or crossed stage boundaries. Malformed records, duplicate launches, unapproved replacements, schedule changes and mixed blocks raise `ValueError`. Preserve the source and resolve issues before interpreting comparisons.

- The three plain pilots are P01, P03 and P05. Proceed only after one or two passes. Otherwise `pilot_stop` means revisit difficulty with fresh missions.
- Once all 18 first-round outcomes are valid, six plain passes or at most one combined pass give `round1_stop`. Otherwise a second 18-slot round is eligible under the [allocation plan](../../study_design/allocation.md).
- `complete` means all 36 scored outcomes are valid. Every report is exploratory, including a completed study. There is no win threshold, adoption decision or automatic follow-up study.
- For each of M01, M02, M05, M06, M09 and M10, compare B and C separately with A. Compare the two-attempt pass counts for a win, loss or tie. Average the two lead token peaks per arm and mission. Report the number of missions with a strictly lower mean peak and the number with complete peak data.
- Divide total team input plus output by verified passes using all valid scored attempts, including failures. Zero deliveries or missing work measurements leave this ratio unknown. The `compaction` summary counts plain scored attempts with any natural compaction among those with observed logs. These measurements are descriptive.

## Outputs

`report.md` summarizes `decision.json`. `allocation.csv` retains every slot. `raw_results.csv` and `records.jsonl` retain every launch, including excluded originals. `summary.csv` separates stage and scored-arm totals. `pairs.csv` gives differences within a repeat. `missions.csv` groups both repeats into one result per mission. `comparisons.csv` includes the selected subset of jointly successful pairs and missing-outcome sensitivity.

First-launch success divides verified initial launches by started slots. Valid outcomes use the final approved replacement when applicable. For incomplete data, all-fail and all-pass columns impute missing outcomes together. Worst and best columns impute them in opposite directions for each arm and its control. Every incomplete comparison remains inconclusive regardless of bounds.
