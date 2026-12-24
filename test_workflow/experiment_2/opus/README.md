# Experiment 2 · Half-size study

**Use the [revised grader and launch scope](revision-v2.md) for the current study.** This page documents the first three pilots. The [original findings](results/pilots/README.md) include the regression grading concern. [Allocation](../../study_design/allocation.md) · [Analysis](ANALYSIS.md)

## Offline validation

The [product](product.json) uses a custom Python exchange, SQLite and pinned Tryton modules. The staged upstream tree is read-only. Each of nine missions has four successive requests, its own synthetic records and one final submission. The six remaining cases are M01, M02, M05, M06, M09 and M10. The [audit receipts](audit/) cover 157 staged facts and 54 seeded defects across all nine cases. Repeated or superseded facts are distinct from final check counts. Reference and alternate solutions passed at all four stages. The starter and each seeded defect failed the expected private checks.

Participants see the starter and the records available at each stage. The [mission loader](cases.py) and domain builders include clarifications from the [first](scored_reader1.md) and [second](scored_reader2.md) readings. The [additional evidence](scored_addenda.py) applies only to the six future cases. The [shared delivery brief](../../study_design/delivery.md) and tool limits are common to all setups.

The pilot protocol hash is `41f3690dd59406d3c4f1402288a6e067f676018fe7b55d6a8c587003c27136ba`. The offline 36-slot preparation hash is `57f6a6067381d1053e626b3cdca13d19be87d57738bcc4eee6b56b30dd4d81bd`. Both match their controls. The latter identifies a candidate, without launch authorization. The existing live command accepts pilot slots only. Any revision of scoring or dispatch requires separate versioning and offline checks. Preserve the original protocol and pilot evidence.

## Reproduce local checks

Use the project PC with the staged environment and existing isolated check slots. From this folder, these commands run offline.

```powershell
$python = '../../../.benchmarks/opus-env/Scripts/python.exe'
& $python -B -m unittest decisions_test report_test
node --test team.test.mjs
node run.mjs --verify-scored
```

The last command checks the candidate inputs and exercises a simulated lead through four releases on one slot. The [individual case controls](controls.py) validate all nine cases separately. No shared runner check establishes that the missions will fill the context window.

The [original evidence](results/pilots/evidence.zip) includes the frozen protocol, input packets, saved changes, events, grading and CSVs. Use fresh output directories. Never replace the archived reports.

```powershell
$base = Join-Path $env:LOCALAPPDATA 'orchestra-2412/opus-half-v1'
& $python -B audit_pilots.py $base results/recheck
& $python -B review_regressions.py results/pilots/evidence.zip results/recheck/diagnostic
```
