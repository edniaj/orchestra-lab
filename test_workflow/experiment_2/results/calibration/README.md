# Experiment 2 · Jetty Supply calibration

**0/4 qualified for context pressure. 4/4 delivered a passing release.** The offline audit flagged 0 attempt(s). The scored phase requires four qualifying runs.

Plain Codex, gpt-6.3-astra, default compaction, no map, no scenario file. Two independent attempts per effort on the same product. Each had four successive owner requests.

[Explore the four context traces](window.html) · [Workload and freight rule review](findings.md)

## Delivery results

| Effort | Run | Lead peak | Team input | Team output | Compactions | Time | Public | Hidden | Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Medium | 1 | 12.43% | 1,616,745 | 9,761 | 0 | 7m 31s | 9/9 | 34/34 | ✓ |
| High | 1 | 19.05% | 2,664,206 | 18,805 | 0 | 11m 29s | 9/9 | 34/34 | ✓ |
| High | 2 | 20.14% | 2,826,356 | 19,220 | 0 | 10m 48s | 9/9 | 34/34 | ✓ |
| Medium | 2 | 12.78% | 1,564,725 | 10,247 | 0 | 7m 27s | 9/9 | 34/34 | ✓ |

Public and hidden counts use the original test methods. The final pass also requires a design and passing added regression coverage. Team input includes repeated and cached history. Elapsed time has no scoring weight.

## Peak lead window by request

| Effort | Run | Dispatch | Scanners | Credits | Freight | Requests ≥30% | Changed and checked | Qualifies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| Medium | 1 | 5.00% | 6.65% | 8.33% | 12.43% | 0 | 4/4 | ✗ |
| High | 1 | 5.58% | 9.68% | 12.36% | 19.05% | 0 | 4/4 | ✗ |
| High | 2 | 6.51% | 11.05% | 13.90% | 20.14% | 0 | 4/4 | ✗ |
| Medium | 2 | 4.89% | 6.85% | 8.21% | 12.78% | 0 | 4/4 | ✗ |

Each trial needs a lead peak of at least 40% and five or more lead requests at or above 30%, plus four changed and checked milestones and a complete delivery record. A milestone check can fail. The pressure criterion measures workload. Only the final grade measures delivery.

## Windows check throughput

| Concurrent checks | Checks per second | Median elapsed | 95th percentile |
| ---: | ---: | ---: | ---: |
| 1 | 0.27 | 3.61s | 3.77s |
| 2 | 0.50 | 3.94s | 4.28s |
| 4 | 0.85 | 4.59s | 4.83s |
| 6 | 1.07 | 5.55s | 6.06s |
| 8 | 1.29 | 5.76s | 5.90s |

Three timed batches per setting, each running the same C1 public checks, with a separate warm-up. Measurements overlap the four calibration leads. The highest tested local rate does not establish the optimal number of concurrent Codex sessions.

[Run CSV](raw_results.csv) · [Per-request measurements](stages.csv) · [Checks](checks.csv) · [Capacity](grading_capacity.csv) · [Audit](audit_flags.csv) · [Evidence archive](evidence.zip)
