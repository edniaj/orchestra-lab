# Experiment 2 · Cross-repository comparison

[Findings](results/README.md) · [Compare all nine attempts](results/reviewed.html) · [Scorecard](results/scorecard.csv) · [Original grades](results/report.md) · [Grader incident](fixture-incident.md)

the owner selected **nine independent first attempts** before any live outcomes were observed. The same three missions go to each of the three setups, even when plain Codex fails. All runs share the model, four successive owner requests, engineering and testing obligations, isolated tools and budgets. The previous calibration blocks remain separate. No baseline success threshold, minimum context occupancy, retries or second round applies here.

| Setup | Contents | Question |
| --- | --- | --- |
| A · Plain Codex | Common environment and [delivery brief](../../study_design/delivery.md) | How does the baseline do? |
| B · Codex with map | A plus a [component map](application-map.md) for the lead and any helpers | Does offering the map help? |
| C · V1 | A plus the [V1 research procedure](../../research/v1.md) for the lead, no map | Does V1 help without the map? |

All use gpt-6.3-astra, medium effort, default compaction and the same CLI. The [schedule](schedule.csv) rotates which setup starts first on each assignment. Nine leads can run concurrently, with up to three optional helpers per team. Eight local grading slots are shared. A fair queue limits simultaneous checks. Each child process gets a fresh AppContainer and separate in-memory SQLite databases. A submitted implementation receives no mid-task private feedback.

## Missions

| Block-local slot prefix | Operational change | Existing Tryton features involved | Final Django record |
| --- | --- | --- | --- |
| P01 | Cold store allocation | Stock assignment, lots, remaining shelf life and old commitments | Assigned lot, quantity and state |
| P03 | Mixed returns | Sale lines, discounts, promotions and amendments | Returned quantity and both price bases |
| P05 | Service period billing | Time entries, project revenue, invoicing and historical rates | Selected work, cost and billable amount |

These identifiers belong only to the Tryton and Django block. Do not join them with similarly named historical pilots. The participant sees the two source trees in a single virtual checkout. A small Django desk application receives actual Tryton exports. The four requests successively introduce an outbound format, a mixed JSON Lines reader, transactional replay and the handoff of a real domain result. The desk receives text directly without a running network service. Sales uses actual sale lines with controlled catalogue prices and a stable in-memory ID. The results are local integration evidence, with no claim about production loads or network recovery.

The [catalog](catalog.lock.json) pins 2,967 Tryton files, 883 Django runtime source files and 1,930 Django documentation and test files. Existing application modules in both frameworks can be changed. The public tests, records and framework test suites stay protected. Changes are private to each team and loaded into isolated processes. The installed framework sources remain unchanged.

## Controls and scoring

The [validated control records](checks/validated/) cover 77 checks on different revisions. Both complete solutions must pass. The unmodified applications must miss required behavior. Each seeded fault has a designated behavioral assertion. Each omission of one file from the reference solution must cause an assertion failure. Omitting the exporter, JSONL reader or desk receiver must fail the final cross-system test. The reference and alternate implementations share some application glue.

During preflight, the original sales starter correctly reproduced a pricing failure. Admission requires that specific failure and no other visible failures on the sales starter. The stock test originally failed to distinguish a missing shelf-life buffer. A lot expiring four days from now can reach a delivery in three days but cannot supply two additional days of usable life. The revised test distinguishes both cases. Initial diagnostic records remain directly under checks/. Use only checks/validated/ and the matched offline receipt for this block.

A delivery must complete all four requests, submit within budget, pass every final public and hidden check and supply a regression test that passed on delivery and detected a real defect. An assertion on the original starter or a preselected bad version counts. For the latter, the same test must also pass on both correct controls. Missing methods, imports and unrelated crashes do not earn detection credit. Review handoff completeness and any disputed outcome separately. Retain all launch records, including failures and incidents. The grader tests this workload, not every upstream test in either framework.

Report per-mission first attempts and verified counts out of three per setup. Compare B and C against A on the same mission. A tie remains a tie. Report all measured tokens including cached history, lead peak input over reported capacity, helper work, and compactions. Peak is the largest single input, not cumulative usage. Time carries zero score weight. This sample is exploratory. No repeatability or statistical superiority claim is justified.

## Offline verification

Use the existing local PC runtime and staging area. The catalogue and activated SQLite images are local build artifacts. Rebuilding a database image can change its binary hash. Never mix observations from separate frozen blocks.

```powershell
$python = '../../../.benchmarks/opus-env/Scripts/python.exe'
& $python -B catalog.py
& $python -B -c "import harness as h; [h.stage_database(n) for n in h.MODULES]"
& $python -B controls.py
node --test team.test.mjs
node run.mjs --verify
```

The simulated run uses disposable clients to verify scheduled prompts, release ordering and rejection of a vacuous submission. No live model runs are started by these commands. The read-only exporter takes a completed block path and a fresh output directory. The launcher refuses an existing evidence directory.

## Reproducing the analysis

The [original evidence](results/evidence.zip) includes the nine launch folders and the protocol. The installed, pinned Windows sandbox and database images are also required. Run from this directory, with `$base` pointing to the original completed block and `$out` a fresh folder outside the block. Never point it at the archived results. The fixture audit executes the saved tests only inside the original isolated grader. No commands here start participant sessions.

```powershell
$python = '../../../.benchmarks/opus-env/Scripts/python.exe'
& $python -B export.py $base $out
& $python -B diagnostics.py $out
& $python -B fixture_audit.py $out (Join-Path $out 'fixture_audit')
& $python -B reviewed.py $out
```

For [independent report reviews](results/review.csv), `review_packets.py BASE FRESH_OUT --blind` randomizes IDs, masks setup names, and omits automation verdicts, session details and tool traces. Keep its sibling key separate from the reviewers. Reviews evaluate the submitted report and tests. They cannot prove every statement about the underlying implementation.
