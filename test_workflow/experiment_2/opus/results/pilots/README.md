# Experiment 2 · Three plain Codex pilots

**The recorded grader passed two of three. All three delivered the tested behaviors.** The only rejection concerns whether the new tests would detect a real defect. The independent check below found a problem with that measurement. Review it before interpreting the difficulty criterion. No scored attempts or retries ran.

The three independent leads ran concurrently on 24 December 2026 from 15:54:50 to 15:58:26 UTC+8. Each received four owner requests. All used gpt-6.3-astra at medium effort with default compaction and no application map or workflow prompt. The model made 169 calls. No helpers, compactions or handoffs occurred.

| Pilot | Elapsed | Peak lead input | Window | Lead and team input | Cached subset | Output | Visible | Hidden | Original pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| P01 · Cold room dispatch | 206 s | 15,351 | 5.94% | 448,768 | 431,418 | 5,987 | 11/11 | 18/18 | Yes |
| P03 · Tuition invoices | 215 s | 16,852 | 6.52% | 481,049 | 463,146 | 6,803 | 12/12 | 17/17 | Yes |
| P05 · Overnight shifts | 197 s | 12,840 | 4.97% | 365,417 | 351,532 | 5,690 | 10/10 | 13/13 | No |

The peak measures the largest single reported input divided by 258,400. The invoice peak included 16,589 cached and 263 uncached input tokens. Totals sum repeated history across requests. Across all pilots, input was 1,295,234 including 1,246,096 cached. Output was 18,480. Timing has zero score weight. See [usage by call](usage_events.csv).

## What the pilots can tell us

The [twelve saved stages](stages.csv) passed every applicable hidden check. Counts overlap across stages. Only the last stage contributes to delivery. Peak input was low even though the staged Tryton tree was large. There were direct reads of Tryton files in just two stages, along with search results across the study. This did not exercise automatic compaction or delegated research. The pilots do not establish a winner, pressure resilience, or a production success rate. No map or V1 attempt ran.

## Why P05 was rejected

The [original runner](../../run.mjs#L109-L130) accepts at least one new test that passed on the submitted version and failed by assertion on the starter. P01 produced one such failure on picking behavior and P03 produced six, including missing ledger effects. All six P05 tests raised AttributeError on missing post, correct or migrate methods. No behavior was tested by that starter replay. Treat the rejection as a measurement concern.

The [grading plan](../../../../study_design/grading.md) allows preselected defective versions. As a **post-pilot diagnostic** we ran only the saved tests on both correct controls and every pre-existing seeded fault, offline. No agent received feedback and no model was run again. Count a fault only if a test passes on the submission and both controls, then fails by assertion on the faulty version.

| Pilot | Tests passing both controls | Faults detected | Example |
| --- | ---: | ---: | --- |
| P01 | 6/6 | 4/5 | Picking priority |
| P03 | 3/7 | 2/7 | Batch rollback |
| P05 | 6/6 | 5/6 | A partial commit after a failed page left 90 in place of 12 |

Four P03 tests raised exceptions on the correct controls and were excluded from this diagnostic. A test may depend on the participant's own implementation. A failed transfer alone cannot prove the test is useless. The P05 page rollback assertion was confirmed against the exact injected fault. [Diagnostic records](diagnostic/sensitivity.csv) · [Test output](diagnostic/logs.json) · [Replay](../../review_regressions.py)

The original 2/3 meets the numerical pilot criterion. A rule accepting this additional regression evidence would produce 3/3 and trigger a difficulty review under the [allocation](../../../../study_design/allocation.md). Keep the original result and the sensitivity finding separate. No new scoring rule has been adopted. A full blinded evidence review remains open.

## Records

[Raw CSV](raw_results.csv) · [Check totals](check_counts.csv) · [Individual checks](checks.csv) · [Source calls](source_calls.csv) · [Audit](audit.csv) · [Automated report](report.md) · [Original evidence with checksums](evidence.zip)

The audit matched the original protocol, run identities, release order, submitted changes and usage totals. It found no recorded leak of future or private paths. The automated report predates the diagnostic. The schedule CSVs preserve their initial state. Keep the evidence archive outside participant workspaces.
