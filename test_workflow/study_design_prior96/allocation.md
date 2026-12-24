# A 96-assignment design with matched controls

[Decision brief](README.md) · [Proposed CSV](layout.csv) · [Offline generator and consistency checks](layout.py)

**Only a proposal.** The 96 entries are placeholders. They contain no runnable tickets or authorizations. Do not pass this sheet to the old queue. The archived [original assignments](../experiment_2/held_out.csv) still have zero launches. Calibration, authoring, review and any future stress study are separate from the scored budget.

## What the 96 buy

| Component | Independent release slots | Workflows | Setups | Fresh attempts per cell | Added rows |
| --- | ---: | --- | ---: | ---: | ---: |
| Main comparison | 8 | Codex and V1 | 2 | 2 | 64 |
| Additional comparison | 4 of those 8 | V1.5, Ryan, pstack and Dex | 2 | 1 | 32 |

Each slot represents a different release with real cross-component work. Briefs, revisions and checks are shared within each release. Two attempts mean two independent sessions and working copies with identical treatment. A second attempt is scheduled even if the first passes. It is never a repair of a failed attempt.

- **Core analysis.** Use the 64 rows marked `core_comparison=yes`. Each of the four cells has 16 observations on eight releases. Average repeats within each release before comparing. Report the number and identities of cells where repetitions disagree.
- **Six-way comparison.** Use exactly the 48 rows marked `all_six_match=yes`. They cover S01–S04, replicate 1. These include 16 core rows already counted above. No second-attempt cherry-picking. Each method has only four matched releases per setup. Differences are exploratory.
- **Compact fallback.** If the secondary comparison must wait, keep the 64 core rows. Do not select missions or extend the study in response to a workflow’s early score. The full 96 is the proposed allocation that preserves the six-way comparison.
- **Explicit tradeoff.** Each set of four releases includes one medium/default, medium/early, high/default and high/early combination. Both settings of each factor therefore appear for every method and map condition. Each particular release uses **one** combination for every method and both repeats. Within a release we can isolate map and workflow differences. We cannot isolate the effect of changing effort or compaction on that same release. Present strata separately. Never call a between-release difference an early-compaction win.

## Assignment and launch rules for a future protocol

1. Before any scored outcome is visible, freeze eight eligible releases and use an independent seeded permutation to bind their IDs to S01–S08. Balance the two groups for domain and scope before permuting within groups. Prefer different products. If missions share a codebase, preserve that grouping in all uncertainty estimates. Never count the same product twice as independent evidence.
2. The [sheet](layout.csv) shows a reproducible counterbalanced ordering of G0/G1 pairs. Use Python 3.12 with seed 24122026 to reconstruct it. Within a workflow, half the pairs offer G0 first. The additional comparisons use the same first-replicate controls. V1.5 is a local variant. The remaining three methods adapt published ideas. Before launch, validate allocation again against the real mission manifests.
3. Create isolated copies, caches where controllable, fresh sessions and private working directories. Never share findings between runs. Keep capacity and simultaneous worker limits equal. Assign slots independently of method, rotate lanes, log order, retries, cache readings, load and provider version. Provider-side cache isolation may remain unknown. Separate repeated instances of the same case where practical.
4. Freeze the guide package, complete instructions, baseline and method fallbacks, budget limits, compaction policies, helper behavior, grader and analysis code. Validate each treatment on non-scored fixtures. For a missing optional map, the worker may inspect the ordinary project. No substitute answer sheet.
5. Use disjoint calibration tasks to verify meaningful difficulty, at least one genuinely changing rule, plausible competing interpretations resolved by evidence, observable integration failures, and useful measurement. A ceiling or floor on those pilots triggers an explicit review before freezing. Never discard a scored mission merely because all methods succeeded or failed.
6. Use the [outcome policy](grading.md). Fix output formats and a maximum spend before launch. A mid-study protocol defect pauses new admissions. A fix requires a versioned audit, archived old outcomes and regrading all affected submissions when possible. Missing evidence that could have changed agent behavior cannot be repaired by rescoring.

## Statistical limit

This is a screening study. Eight repeated releases leave eight release-level contrasts at most. The four-release screen cannot establish an overall winner. Report pair-level outcomes, practical differences, repeated-run disagreement and sensitivity to removing each release. The observed tasks can guide a later sample-size calculation. No claim about small effects, equivalence or arbitrary production repositories follows from a score difference here.

The 96-run budget is a count of assignments. It does not guarantee a time, token or financial cost.
