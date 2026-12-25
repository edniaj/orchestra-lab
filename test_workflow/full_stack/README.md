# Three-way workflow comparison

**Completed 24 December 2026.** [Results and limitations](findings.md) · [Review of failures and repair](case_review.md). The instructions below describe the original environment. All slots have run. The runner has changed since the comparison. In the original study workspace with private fixtures and records, use `node test_workflow/full_stack/verify_records.mjs --final --snapshot` to check the original archived files and the other 27 frozen inputs. Without `--snapshot` the verifier detects differences in the current checkout.

The [frozen inventory](missions.json) describes 18 fresh first attempts across six Tryton and Django missions. Compare plain Codex and Orchestra on the same Codex model with [pstack](https://github.com/cursor/plugins/tree/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack) in Claude Code on Opus 5.6. This compares the systems people actually run. Switching both model and controller prevents assigning a difference to pstack alone. The [earlier comparison](../experiment_2/progressive/README.md) used a research prompt for pstack. Its results stay separate. The manifest describes preparation only. See [the scorecard](results/index.html) for actual starts, submissions and grades.

## What the manifest records

The [catalog lock](../experiment_2/tryton_v3/catalog.lock.json) identifies the 5,780 shared files. The [first cohort](../experiment_2/workflow_v4/study.py) supplies stock, sales and billing. The [second](../experiment_2/workflow_v5/study.py) supplies cycle counting, campaign funding and forecasting. Both use the [shared delivery requirements](../study_design/delivery.md).

Paths in `sources` and `private_graders` are relative to the repository root. Those host files are withheld. The one-shot task gives each arm the same starting files and all four requests and records in chronological order at the outset. No additional maps, scenario file or guidance files. There are 5,797 files per assignment. This changes how requests arrive compared with the staged studies.

## Offline check

From the repository root on the existing Windows benchmark host, run

```sh
node test_workflow/full_stack/build_manifest.mjs --check
```

This uses the local catalog and `.benchmarks/opus-env/Scripts/python.exe`. It compares the catalog checksum and participant packages with the original pins, checks the listed source and grader files exist, and compares the generated inventory with `missions.json`. The six participant checksums come from the `participants` fields of the original progressive-v4 and progressive-v5 protocols. Use `--write` to regenerate only this manifest.

## Run and interpret

Run `node test_workflow/full_stack/study.mjs --check` to build the six bundles offline. With a signed-in Claude Max executable in `CLAUDE_LOCAL_EXE` and the pinned Codex CLI signed in through ChatGPT, `--live` records the protocol and starts only unclaimed directories. One process owns the queue. Do not delete a failed slot. The grader can resume on saved submissions with `--grade`. Run `node test_workflow/full_stack/export.mjs` to refresh the scorecard and CSVs.

The default Orchestra path uses its confirmed-brief controller, research, planning, private workspaces, checks and independent verification. One repair is allowed. No manually selected skills or Arena. The benchmark replaces Git delivery with an in-memory snapshot check and the same public grader as the other arms. Plain Codex uses one isolated lead. Native pstack starts its Poteto Mode router with its pinned skill tree, approved project tools and Claude subagents. It cannot use external services, host shell, publishing or a separate vendor's model. All three have the same project visibility, edit rules, regression convention and public checks. Use medium effort and default compaction. Host accounting stops work at the first observed excess over the frozen token and time budgets. Token usage can be reported after the work that spent it.

Pass requires submission, green public and hidden checks and a working regression that detects an original fault. A partial candidate can be graded for diagnosis without earning delivery credit. Count defects caught separately. Time is descriptive only. Raw events, public check logs, submissions and host evaluations stay in per-attempt folders. No private chain of thought or full conversations. One observation per cell cannot establish universal superiority.

## Reading the evidence

The [official Claude package](https://github.com/cursor/plugins/tree/200f83121db39557df1aaed3bd11738d6b4f2eff/harness/pstack/claude-code) and [its lock](claude-pack.lock.json) include platform-specific instructions. The [router](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/harness/pstack/claude-code/skills/poteto-mode/SKILL.md#L110) can load another procedure. A successful file read establishes access. Whether the worker applied those instructions well needs separate evidence. A missing read can mean the procedure was skipped or its path was unrecognized. The stock assignment illustrates why startup and playbook use are separate fields.

- **Peak input** is the largest reported input to one model request. Compare the absolute token count and the worker's reported capacity. The count does not reveal how many facts were useful, lost or restored. A recorded zero for compactions only covers notifications the host provided.
- **Main** on Codex is one session. On Orchestra it covers the research lead, planner and verifier in separate sessions. A peak is the largest single request among them. Researchers, builders and repair workers are helpers. **Max** includes all workers.
- **Team input** adds every call including repeated cached context. Claude's total includes cache creation and reads. Use the final per-model totals for native input and output. Claude stream figures can undercount output substantially. Keep worker-level native output out of comparisons. Never add a result row to its own stream in [usage.csv](results/usage.csv).
- **Time to verified delivery** includes grading. Parallel jobs can contend for resources. This study measures neither subscription cost nor intrinsic model latency.

After the regular export, `node test_workflow/full_stack/trace.mjs` writes [worker windows](results/windows.csv) and [activity](results/activity.csv) for finished attempts only. This descriptive supplement leaves the protocol, grading and rankings unchanged. Project calls include failed attempts. Claude tool requests are tracked separately to avoid double counting. A project check invocation may cover many test cases. Native per-worker output is intentionally blank. Blank values elsewhere can be unavailable or inapplicable. Helper requests and observed worker IDs measure different things.

The [fault matrix](results/faults.csv) lists the hidden control associated with each seeded defect. A 1 means an eligible submitted regression caught the defect. A 0 means no credit for that defect. Blank entries await a usable grade. The [grader](../experiment_2/tryton_v3/grade.py#L24-L55) checks that the test passes on the submitted solution and two good implementations before counting a failure on a seeded variant. These are faults in deliberately altered fixtures, not counts of defects remaining in a submission.

Use `.benchmarks/opus-env/Scripts/python.exe -B test_workflow/full_stack/faults.py` to regenerate this matrix. After the last export run `node test_workflow/full_stack/verify_records.mjs --final` to reconcile protocol hashes, assignments, raw test outcomes and summaries. These checks require no model calls. The archived grade fingerprints the regression tests. It does not include a digest of the whole submitted patch.

## Why the token totals differ

Run `node test_workflow/full_stack/usage_breakdown.mjs` to reproduce [Codex call accounting](results/call_usage.csv) and [overlapping file reads](results/read_overlap.csv) from completed pairs. Claude's stream does not provide the same per-call detail. Use its final totals for cross-host comparisons. [Case notes](case_review.md) review observed discrepancies against the requests.

The command groups each Codex output with the tool request it emitted or the final response. Input is grouped by the preceding action in that worker's session, with a separate opening row. Input minus cache reads includes tool results, repeated instructions outside the cache and material generated on the previous turn. For example, a call after writing a test can include the text of the new test. The grouping estimates where input accumulated. It cannot attribute every individual token to a file or measure private reasoning time. The totals reconcile with the raw meters. File overlap counts each distinct path within a mission once when multiple workers successfully opened it. Two readers can inspect different ranges of that file.

For the first two missions the extra 1,249,940 tokens versus plain Codex consist of 1,018,720 cached input, 206,103 other input and 25,117 output. Against native pstack the extra 1,762,758 tokens consist of 1,915,800 more cached input, 80,408 less other input and 72,634 less output. Neither comparison is a bill. Cache accounting and rate schedules differ between hosts. No compaction events appeared in these six records.
