# Why the study changed

[Current design](README.md) · [Full earlier review and disagreement](../study_design_prior96/review.md) · [Evidence checked locally](evidence.md)

**the owner selected Opus 5.6 Max’s recommendation** for the first production study. the owner also selected a separate evaluation of V1.5, Ryan, pstack and Dex. This supersedes my earlier four-condition proposal.

## Who did what

- Claude Opus 5.6 at maximum effort chaired three separate Claude reviewers covering statistics, production engineering and adversarial grading. Opus recommended 72 scored attempts, 12 missions, two repeats, two comparisons against plain Codex, a map-only treatment, a single medium/default setting and deferral of forced compaction.
- Claude Fable 5.2 supplied a separate critique. It emphasized traceability of requirements and the importance of distinguishing the available information from how agents investigate. Its smaller 48-run design was not selected.
- Both Claude reviews used a short anonymized brief covering the setup, outcomes and constraints. They did not inspect source code, build the fixtures or run any benchmark attempts.
- Three fresh Codex reviewers and the lead examined the local evidence and runner. Findings included the small product inside a large checkout, the difference between receiving a map and reading guides, common research instructions in the baseline and a rollback test coupled to a particular Django signal.

## Decisions adopted

Retire the 96-run design. Keep the old files and calibration results. Use separate unscored pilot missions, then a maximum of two scored rounds of 36, with the [Opus thresholds](allocation.md). Replace the checklist that prescribed research and mandatory pre-edit design with shared outcome requirements. Keep architecture compatibility and regression testing obligations equal. Use an application map alone in the map condition. The follow-up and the [conditional stress proposal](stress.md) are outside the main study.

My earlier recommendation included guided V1 to measure an interaction. Opus left it out to prioritize more paired missions with repeats. The selected design therefore cannot answer whether V1 adds value on top of an added map. This is an explicit tradeoff.

Opus suggested an application around 200,000 lines and a separate stress test only if at least 6 of the 24 plain scored attempts compact naturally. These are planning proposals, not measured facts. No production-sized application or new grading infrastructure has been certified yet.
