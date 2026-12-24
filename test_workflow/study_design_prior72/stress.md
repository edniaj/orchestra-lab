# Compaction stress study · deferred

[Current design](README.md) · [Historical proposal](../study_design_prior96/stress.md)

Do not build or run a dedicated stress study now. Measure context utilization, natural compaction events and handoffs during ordinary delivery. No production attempt needs to reach a particular window percentage to qualify.

Under the selected Opus plan, reconsider a **separate 16-run forced-compaction study** only if at least 6 of the 24 scored plain Codex attempts experience natural automatic compaction. Count attempts with an event, not the total number of events. Exclude pilots and added-map attempts. Do not count planned restarts. If the second round never runs or the logs are incomplete, leave this trigger unestablished.

Meeting that threshold is grounds to revisit the question. It grants no launch permission. Preserve production results separately. The stress study has no scheduled slots.
