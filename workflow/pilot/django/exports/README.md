# Archived Django pilot data

These tables describe the six historical Django blocks from 24 December 2026. They exclude the proposed large-repository missions. The original [submission CSV](../outcomes.csv), [worker records](../records.json), [accounting](../usage.json), [grader records](../grades.json) and [protocol](../protocol.md) are preserved. These exports reshape recorded data without rerunning or rescoring it.

| File | Grain | Join |
| --- | --- | --- |
| [outcomes.csv](../outcomes.csv) | 30 submissions, including inputs, peaks, acceptance counts and patch hashes | id + role |
| [blocks.csv](blocks.csv) | 6 blocks with UTC times, CLI, trigger and pinned inputs | id |
| [workers.csv](workers.csv) | 48 actual worker sessions | id + worker |
| [usage-events.csv](usage-events.csv) | 307 reported usage events in source order per worker | id + worker + event_no |
| [source-calls.csv](source-calls.csv) | 658 source lookups including unsuccessful calls and original arguments | id + worker + call_no |
| [attribution.csv](attribution.csv) | 72 links from submissions to the workers charged to each | id + role + worker |

Use workers for total physical usage. Use attribution to compare methods. Several methods reused the same two scouts per block and each was charged their full cost. Joining attribution directly to both event tables will multiply rows. Aggregate each table to worker level first.

Block times include multiple methods. Worker offsets are milliseconds from the driver start. Neither supplies independent ticket-to-verification latency per submission. Usage events preserve zero entries and the recorded compaction field. Do not count events as confirmed model requests or sum cumulative compaction counters. Use workers for completed compactions. The reported input peak estimates window usage. A blank trigger means the threshold was left at default.

The larger historical comparison lives in [baseline-cases.csv](../../baseline-cases.csv). It includes these same Django submissions. Do not concatenate the two as independent samples. The combined CSV pack also includes baseline-summary.csv. File links above use the repository layout.
