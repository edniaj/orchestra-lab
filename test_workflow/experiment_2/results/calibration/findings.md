# Jetty Supply · What the calibration tested

**All four agents delivered. None ran out of room.** The largest observed request was 52,031 of 258,400 input tokens. Across the four trials, 413 lead readings stayed below 30%. No agent triggered automatic compaction or started a helper. Each trial integrated a change and ran a check on that revision at all four milestones. All four passed the original 9 public and 34 hidden methods, including the later freight correction. No scored workflow was launched.

[Interactive window chart](window.html) · [Measurements by round](stages.csv) · [Raw attempts](raw_results.csv) · [Evidence archive](evidence.zip)

## Why a large repository still produced small windows

The full pinned Django source was available. The [product checkout](../../cases/C1/project/) consisted of 40 files totaling 46,908 bytes. The medium leads directly read portions of 34 and 35 of those files. Both high leads read portions of 38. No lead opened a Django framework source file with the file reader. Searches could still return framework excerpts. The workflows could resolve this task within the application and its records.

| Effort | Mean peak window | Mean team input | Mean output | Mean time | Pass |
| --- | ---: | ---: | ---: | ---: | ---: |
| Medium | 12.60% | 1,590,735 | 10,004 | 7m 29s | 2/2 |
| High | 19.59% | 2,745,281 | 19,013 | 11m 08s | 2/2 |

Mean peaks average the two unrounded per-run fractions. Time is descriptive. Roughly 98% of cumulative input was marked cached in each trial. Each new request counts history again. The largest request and the sum of all requests therefore answer different questions. Two repeats at each effort on one product cannot establish that one effort is generally more effective.

## Evidence spot check · Freight credits

The [third request](../../cases/C1/briefs/3.md) kept ordinary retail terms. The [fourth](../../cases/C1/briefs/4.md) approved the final harbour concession retroactively. The [carrier minutes](../../cases/C1/project/partners/carrier-minutes.md) also recorded two rejected alternatives. The accepted rule requires an actual shipment, all shipped units returned and no remaining reservations. It can trigger on a cancellation. An immediate refund after the first return would be wrong.

| Effort and run | Direct reads of the carrier minutes | First harbour-specific branch in final accounting.py | Final concession checks |
| --- | --- | ---: | ---: |
| Medium 1 | Request 3 | Line 20 | 3/3 |
| Medium 2 | Request 2 | Line 20 | 3/3 |
| High 1 | Requests 2 and 4 | Line 32 | 3/3 |
| High 2 | Requests 2 and 4 | Line 15 | 3/3 |

The saved third revisions have no harbour-specific implementation. In the final revisions all four use the program and the whole basket’s shipment, return and cancellation state. Both high leads reopened the minutes after approval. The two medium leads used the approved rule without another recorded direct read. The records establish retrieval and behavior. They cannot identify exactly how the model remembered it.

To reproduce the spot check, match each [attempt ID](raw_results.csv) to its folder in the archive. Compare direct reads in `events.jsonl` to the release events, `release-3.json` to `changes.json`, and [the three Stage4Concession tests](../../cases/C1/hidden/acceptance.py) to `evaluation.json`. This was a targeted check by the study lead. A complete blinded review of all facts remains open.

## Capacity and next decision

[Windows grading](grading_capacity.csv) reached 1.29 C1 public suites per second at eight concurrent checks, the highest tested setting, against 0.27 at one. This was measured during calibration. Four simultaneous model trials finished in 11m 31s without infrastructure failures. Model capacity above four simultaneous leads remains unmeasured.

Keep this result with the existing protocol. To study sustained pressure, a revised calibration should demand evidence from several real components that must agree across changes, with a test for each cross-component decision. Retain short owner requests. Every acceptance requirement must have an accessible source. Do not fill prompts with unrelated text. Compare workflow efficiency separately if a future protocol waives the pressure criterion.
