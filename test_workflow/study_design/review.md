# Why the study changed

[Current design](README.md) · [Full earlier review and disagreement](../study_design_prior96/review.md) · [Evidence checked locally](evidence.md)

**the owner chose the three Opus setups and then halved the sample.** The [current allocation](allocation.md) has three unscored pilots and up to 36 scored attempts. Only the pilots are authorized after offline checks pass. Scoring and the [separate workflow evaluation](comparison.md) require explicit approval.

## Who did what

- Claude Opus 5.6 at maximum effort chaired three separate Claude reviewers covering statistics, production engineering and adversarial grading. Opus recommended 72 scored attempts, 12 missions, two repeats, two comparisons against plain Codex, a map-only treatment, a single medium/default setting and deferral of forced compaction.
- Claude Fable 5.2 supplied a separate critique. It emphasized traceability of requirements and the importance of distinguishing the available information from how agents investigate. Its smaller 48-run design was not selected.
- Both Claude reviews used a short anonymized brief covering the setup, outcomes and constraints. They did not inspect source code, build the fixtures or run any benchmark attempts.
- Three fresh Codex reviewers and the lead examined the local evidence and runner. Findings included the small product inside a large checkout, the difference between receiving a map and reading guides, common research instructions in the baseline and a rollback test coupled to a particular Django signal.

## What the smaller study keeps

The [original Opus design](../study_design_prior72/README.md) replaced the 96-slot plan. Both versions remain archived with their original thresholds. The current study retains two comparisons with plain Codex, one map-only setup, one V1 setup without a map and a [shared outcome brief](delivery.md). All teams have equal engineering and testing obligations. The shared brief leaves the research sequence open and requires no pre-edit note.

The earlier committee proposal included guided V1 to measure an interaction. Opus left it out to prioritize more paired missions with repeats. The selected design therefore cannot answer whether V1 adds value on top of an added map.

## Local adaptations

Each domain contributes one pilot and two scored missions. With only six paired missions and two rounds of 18, results remain exploratory. The [smaller study’s stopping rules](allocation.md) check for uniformly easy or very difficult work. Neither the original adoption thresholds nor the [compaction trigger](stress.md) applies.

Opus suggested roughly 200,000 application lines as a planning target. The custom partner exchange uses Tryton 7.0.64 modules and SQLite. The [staged Tryton source](../experiment_2/opus/product.json) contains 128,454 Python lines and 55,681 XML lines excluding tests. Those counts do not measure the size of the custom exchange or the difficulty of any mission. Validation is in progress.
