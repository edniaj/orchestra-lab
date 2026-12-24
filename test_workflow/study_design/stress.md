# Compaction stress study · deferred

[Current design](README.md) · [Original Opus proposal](../study_design_prior72/stress.md) · [Earlier committee proposal](../study_design_prior96/stress.md)

Do not build or run a dedicated stress study now. Measure context utilization, natural compaction events and handoffs during ordinary delivery. No production attempt needs to reach a particular window percentage to qualify.

**There is no compaction trigger in the half-size study.** Of the scored A attempts with observed logs, report how many experienced at least one automatic compaction. Show coverage out of at most 12 plain scored slots. Exclude pilots, B and C. Count each affected attempt once and record planned restarts separately. Missing logs leave compaction unknown.

Opus originally suggested revisiting a separate 16-run study if at least 6 of 24 plain scored attempts compacted naturally. That proposal belongs to the archived 72-slot design. No stress study is scheduled or authorized.
