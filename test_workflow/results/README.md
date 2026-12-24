# Experiment 1 · 24 December 2026

**40/40 scored attempts passed.** The rankings show differences in efficiency. A single attempt per configuration leaves repeatability and the quality of the agents’ reasoning open.

**[Final V1.5 and plain Codex comparison](migration/report.md)** · For schema migration with default compaction, both passed 6/6 hidden tests with the specification and 3/6 with it blank. Both allowed the same conflicting product identifiers. The original 40 scores exclude all seven follow-up attempts.

**[Separate Wave 2 retest with an empty scenario](scenario_probe/report.md)** · Six additional plain Codex attempts passed all fixed public checks. All six failed at least one hidden check. Four attempts had a matching full-specification baseline and all four baselines had passed. [Which requirements disappeared](../scenario_probe/README.md) explains why the results must be interpreted separately.

| Results | What the table compares | Pass |
| --- | --- | ---: |
| [Wave 1 · all 20 ranked](wave1/ranking.md) | Five workflows × guidance on/off × early/default compaction on interrupted downloads. [Ten averages](wave1/averages.md) combine guidance settings. | 20/20 |
| [Wave 2 · retained runs](wave2/report.md) | Order edits, sales reports and schema migration. The owner reduced the original 60 assignments to 15 after seven started. | 15/15 |
| [V1.5 · paired results](v1_5/report.md) | Five new attempts against the saved Codex and V1 runs. [The changes](../v1_5/README.md) affect several instructions together. | 5/5 |

## Which workflow would I pick?

**Plain Codex** leads the [six-way comparison](combined/ranking.md) at 100.0, followed by **V1.5** at 92.6. This comparison uses only the three unguided conditions all six completed. Order edits gets half the weight. Downloads gets the other half, split between early and default compaction. The two workflows averaged 7.19% and 7.35% peak lead window use, 367k and 430k team input tokens, and 4m 22s and 4m 24s respectively.

**Downloads** is where V1.5 looks promising. With time excluded, early Codex leads the [original 20](wave1/ranking.md) at 97.6. In the [22-run table including V1.5](combined/M4.md), early V1.5 scored 98.0 and early Codex scored 96.1. Both ran without a map. V1.5 used 15,893 fewer team input tokens and its largest lead input was 147 tokens smaller. The best measurements used to scale the scores change when new configurations join a table.

**V1.5 versus V1** with the same unguided setup and default compaction reduced the peak from 27,887 to 19,434 tokens on downloads, cut team input by 51% and finished 88 seconds sooner. On [order edits](combined/M1.md) it used 24% more input and took 25 seconds longer. [Sales reports](combined/M2.md) has guided V1 only. [Schema migration](combined/M3.md) has no V1 run. The evidence does not isolate which instruction mattered.

## Reading the columns

- **Guidance ✓** means the root map and topic guides were available. A dash means no added map. Every attempt still had the same task-specific `SCENARIO.md` and [delivery requirements](../delivery.md). Access to a guide does not establish that an agent opened it.
- **Early ✓** means a trigger at 18,500 tokens, about 7.16% of the reported 258,400-token window. A dash means default. Of 18 early attempts, 12 recorded one team compaction, three recorded two and three recorded none. The 22 default attempts recorded zero. No lead request exceeded 35,799 tokens (13.85%). This study cannot resolve performance under sustained window pressure.
- **Peak window** is the largest reported input to a lead request divided by the lead’s window. **Team input** sums input across requests by all leads and helpers, including cached and repeated history. **Time** runs from ticket release through verification under concurrent load. V1.5 ran later. Helpers and replacement leads have their own windows.
- **Score** keeps the 4:3 ratio between peak window (57.14%) and team input (42.86%). For each measure, divide the best passing value in that table by the row’s value. Time has zero weight including ties. These weights were chosen after seeing results. **Pass** counts verified deliveries out of attempts. The score is descriptive. A blinded assessment of context quality remains open. Each table links to its [historical version with time](with_time/combined/ranking.md).

## Evidence and scope

The synthetic product cases ran against Django 5.2.8 with the same model and high reasoning effort. Wave 1 ran on the Mac. Wave 2 ran on Windows with Mac grading. V1.5 matched each earlier host. [Throughput](combined/throughput.md) covers the overlapping original waves. The [retained list](retained.csv) and [follow-up plan](../v1_5/plan.csv) identify all scored assignments. Four Windows checkout failures occurred before ticket release. These were restarted after enabling long paths for the child processes and are [archived separately](desktop/setup-failures.zip).

- [All 40 measurements in one CSV](combined/all_40.csv) · [35 original raw rows](combined/raw_results.csv) · [5 follow-up raw rows](v1_5/raw_results.csv)
- [40 original comparisons](combined/comparisons.csv) · [11 follow-up comparisons](v1_5/comparisons.csv) · [Wave 1 scorecard](wave1/scorecard.md)
- [Original audit](combined/audit.csv) · [Follow-up audit](v1_5/audit.csv) · [Original usage events](combined/usage_events.csv) · [Original workers](combined/workers.csv) · [Follow-up workers](v1_5/workers.csv)
- [Mac calibration](wave0/README.md) · [Desktop controls](desktop/checks.zip) · [Wave 1 archive](wave1/evidence.zip) · [Wave 2 archive](wave2/evidence.zip) · [Mac V1.5](v1_5/mac/evidence.zip) · [Windows V1.5](v1_5/pc/evidence.zip)

The original archive audits cover 87 distinct session IDs. Rerun [the evidence analysis](../analyze_evidence.py) and [follow-up comparison](../v1_5/compare.py) in fresh output directories to check the saved trials. [The ranking script](../rank.py) rebuilds the ranked views from the stored CSVs. No model call is needed. [Experiment 2 calibration](../experiment_2/results/calibration/README.md) is a separate study.
