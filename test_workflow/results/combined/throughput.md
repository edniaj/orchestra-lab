# Two overlapping waves

35 attempts in 55.24 minutes across two hosts. The waves overlap. Compare durations only within each mission.

# Throughput at four concurrent assignments

The Mac finished 20 attempts in 37.26 minutes. That is **32.2 attempts per hour** and **32.2 verified deliveries per hour**.

The interval runs from the first setup timestamp to the last verdict, including gaps and the end of each wave. An assignment can have multiple research helpers. They share its budget.

| Time per attempt | Mean seconds | Observations |
| --- | ---: | ---: |
| Prepare the repo and check prerequisites | 2.07 | 20 |
| Initialize before ticket release | 1.49 | 20 |
| Visible check intervals, overlaps counted once | 5.30 | 20 |
| Independent grading when submitted | 3.14 | 20 |
| Remaining ticket time | 395.92 | 20 |
| Total from ticket release through verdict | 404.36 | 20 |

The four slots were occupied for **91.2%** of their combined time. At these observed durations, four fully occupied slots would average **35.3 attempts per hour**.

This estimate holds job durations fixed. It cannot predict the throughput at eight slots. The remaining time includes remote model work, tool calls, network waits, handoffs and coordination. Some model work can overlap local checks. The logs cannot isolate server queue time or identify a hardware ceiling.

## Context measurements

The [per-attempt CSV](timing.csv) reports the largest input seen by a lead as a percentage of its own capacity. Direct lines count only file reads. Repetition counts later reads of the same lines at an identical revision across a team. Rechecks can be useful. The [compaction CSV](compactions.csv) lists the nearest positive usage readings in the same session around each completed compaction. Blanks indicate no corresponding observation. The lead handoff starts a fresh session and is tracked separately.

Use the [raw results](raw_results.csv) for success, context, token and timing measures and the [audit](audit.csv) for the common checks. Team input includes cached tokens across multiple calls. Fact recall and irrelevant retrieval require separate review.

# Throughput at four concurrent assignments

The Windows PC with a Mac grader finished 15 attempts in 26.55 minutes. That is **33.9 attempts per hour** and **33.9 verified deliveries per hour**.

The interval runs from the first setup timestamp to the last verdict, including gaps and the end of each wave. An assignment can have multiple research helpers. They share its budget.

| Time per attempt | Mean seconds | Observations |
| --- | ---: | ---: |
| Prepare the repo and check prerequisites | 51.07 | 15 |
| Initialize before ticket release | 1.63 | 15 |
| Visible check intervals, overlaps counted once | 10.30 | 15 |
| Independent grading when submitted | 4.69 | 15 |
| Remaining ticket time | 243.35 | 15 |
| Total from ticket release through verdict | 258.35 | 15 |

The four slots were occupied for **73.2%** of their combined time. At these observed durations, four fully occupied slots would average **46.3 attempts per hour**.

This estimate holds job durations fixed. It cannot predict the throughput at eight slots. The remaining time includes remote model work, tool calls, network waits, handoffs and coordination. Some model work can overlap local checks. The logs cannot isolate server queue time or identify a hardware ceiling.

## Context measurements

The [per-attempt CSV](timing.csv) reports the largest input seen by a lead as a percentage of its own capacity. Direct lines count only file reads. Repetition counts later reads of the same lines at an identical revision across a team. Rechecks can be useful. The [compaction CSV](compactions.csv) lists the nearest positive usage readings in the same session around each completed compaction. Blanks indicate no corresponding observation. The lead handoff starts a fresh session and is tracked separately.

Use the [raw results](raw_results.csv) for success, context, token and timing measures and the [audit](audit.csv) for the common checks. Team input includes cached tokens across multiple calls. Fact recall and irrelevant retrieval require separate review.
