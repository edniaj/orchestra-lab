# Progressive disclosure · Six missions

**Complete · 42/42 passed.** [Findings](findings.md) · [Final scores](scores.html) · [Scores CSV](scores.csv) · [Raw CSV](raw_results.csv) · [Before and after](comparison/comparison.md) · [Sensitivity](sensitivity.csv) · [Review](review.csv)

[Guide usage by run](map_access.csv) · [Root index](repo/AGENTS.md) · [Example module](repo/trytond/modules/stock/DIRECTORY.md) · [First three reports](v4/results/report.md) · [Next three reports](v5/results/report.md)

the owner approved 42 fresh attempts with a plain Codex control. The [first three](v4/schedule.csv) are stock, sales and billing. The [next three](v5/schedule.csv) are cycle counting, campaign funding and project forecasting. Each setup gets the same four requests and the same application sources per mission.

| Assignment | Navigation | Research recipe |
| --- | --- | --- |
| A | Existing repository only | Plain Codex |
| B | Root index and optional directory maps | Codex |
| C | Same as B | V1 |
| D | Same as B | V1.5 |
| R | Same as B | Ryan adaptation |
| P | Same as B | pstack adaptation |
| X | Same as B | Dex adaptation including a fresh lead |

A versus B asks whether this navigation package helps Codex. B versus the other five guided setups compares research instructions with navigation held constant. The same gpt-6.3-astra model runs at medium effort and default compaction. Source data, hidden checks, supplied examples, business records, per-attempt budgets, helper limits and workflow texts are bound to the original protocol for each release. All runs have the same common delivery brief. Use of a local guide is optional. No workflow has a separate scenario guide. Each setup is a local adaptation.

## How the guides work

The [pstack prompt](../../research/pstack.md) asks the lead to delegate independent investigations, keep evidence references and reconcile gaps. This tests a research strategy within the shared runner. The full external pstack architecture was outside the experiment. The labels for [Ryan](../../research/ryan.md) and [Dex](../../research/dex.md) also refer to local adaptations.

The [directory generator](maps.py) has no mission inputs. A separate engineer built it using the frozen catalog. It statically indexes all 5,780 source files and 1,018 directories. It emits 1,422 short pages across the three source roots. Two more pages describe the public tests and handoff application. The root and all pages live in [repo](repo), an overlay for the pinned source checkout. Source-file links resolve inside that checkout. Only the root is automatically included in each guided worker's instructions. Normal file reads and repository search expose the directory pages to workers and their helpers. Source tools cannot edit the maps. A page summarizes the starting source and may grow stale during edits.

[Preparation](prepare.py) rechecks original controls, compares both frozen protocol IDs, verifies that generated pages match the stored overlay and hashes the guide package. The [dry run](run.mjs) checks the presence or absence of the directory maps, release order and rejection of empty work before any launch. The [collector](collect.py) checks each worker's root delivery, source version, exposure events, checkpoint chains, graded results and the original files in its archive. Direct opens, search snippets and listing paths are distinct. No access count proves how a team used the information.

## Interpretation

A pass requires all requests, a timely submission, all supplied and hidden checks and a test that detects a regression by assertion. The [score function](../workflow_v5/scores.py) prioritizes mission passes. Only workflows passing all selected missions receive an efficiency score. Use the smallest eligible mean peak divided by each workflow's mean peak with weight 4/7, and the smallest eligible total team input divided by each workflow's total with weight 3/7. Scale to 100. Each run contributes its largest individual lead window. Dex uses the larger of its two leads. Input includes cached history and helpers. Time and regression coverage are recorded separately. Report the combined six-mission result as a descriptive comparison. One attempt on each of six related releases cannot establish a general winner.

Only F01–03 have complete [earlier results](../workflow_v4/results/README.md) for a paired before-and-after comparison. B previously received the root map alone. C, D, R, P and X previously had no added maps. A repeats the same unguided treatment. Run-to-run differences, calendar time and the new wording of the root map limit causal claims. The owner [stopped F04–06](../workflow_v5/retired/interrupted.json) before any original grades. Those interrupted records are excluded.

## Grader startup incident

The original expansion was stopped at 18:34:31 UTC+8. Its interrupted verification processes left temporary Windows grader profiles behind. During initial guided startup twelve of fourteen attempts could not create their grading environment. The two remaining clients were stopped before submitting. The complete affected group had zero submissions and zero grades. Its 141 evidence files are [archived separately](incident/startup.zip) with a checksum listing. It consumed 2,926,780 team input tokens outside the scored sample.

The eight named temporary profiles were recreated after checking the slot locks. Eight simultaneous isolated checks confirmed all 24 expected assertions. The clean group started at 18:37:55 with new sessions, unchanged guide package and the same grading rules. All 42 intended scores come from this clean schedule. No scored failure is replaced.
