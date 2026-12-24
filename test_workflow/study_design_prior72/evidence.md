# What the earlier evidence actually supports

[Decision brief](README.md) · [Workload example](workload.md) · [Committee review](review.md)

## Experiment 1

**All 40 scored runs passed given a prominent product specification.** Those attempts still answer questions about relative work on a specified job. Accuracy was at the ceiling. The label “without guidance” meant no extra repository map. All runs had standard documentation, a specification and the [common engineering brief](../delivery.md). The task was more structured than a bare coding request.

The [six blank-file Codex probes](../results/scenario_probe/report.md) and [one V1.5 probe](../results/migration/report.md) all lacked the map. In the matched schema comparison both failed three checks for the same missing equality constraint. Both had passed with the specification. The probes removed business decisions as well as convenient pointers. They do not measure map value, prove how other workflows would perform or diagnose a compaction failure.

### Did an agent offered a guide actually read it?

| Assigned workflow | Guided attempts | Attempts with at least one direct optional guide read |
| --- | ---: | ---: |
| Codex | 4 | 0 |
| V1 | 3 | 2 |
| Ryan adaptation | 3 | 3 |
| pstack adaptation | 3 | 0 |
| Dex adaptation | 2 | 0 |
| Total | 15 | 5 |

Derived from [35 original records](../results/combined/raw_results.csv) and [5 later V1.5 records](../results/v1_5/raw_results.csv). V1.5 had no guided attempts. Each guided worker received the map. A [direct read](../runner/telemetry.mjs#L48-L60) counts a successful nonempty file read under the guides directory. That metric alone omits search excerpts. Empty fact-application fields are unmeasured. None of these counts shows that reading a guide caused better performance.

I also counted [returned search excerpts](../runner/workspace.mjs#L177-L208) across every worker in these 15 attempts. **Zero of 926 excerpts came from an optional guide**, including zero of 69 in guided Codex. All four guided Codex attempts received the root map but retrieved no guide body through either logged route. The map itself may have been useful. [Per-attempt evidence](guides.csv) includes the archive and log path. Run [guide_audit.py](guide_audit.py) with Python 3.12 to recheck the frozen files offline. Filename listings are excluded from content searches. One pstack search error returned no text.

The [original map](../guidance/README.md) covered Django. The [retired Experiment 2 package](../experiment_2/maps/R1/AGENTS.md) describes the application and advises how to select material and interpret dates. The [selected replacement](comparison.md) uses a single application index without optional guides or research coaching. Evidence about the original package does not establish the value of the replacement.

## Experiment 2 before the hold

- [Four independent calibrations](../experiment_2/results/calibration/README.md) passed 9/9 public and 34/34 private methods. The maximum observed lead input was 52,031 of 258,400 tokens. [All four](../experiment_2/results/calibration/findings.md) saw the freight proposal before its adoption. No helper or compaction occurred. There is no scored comparison.
- [Input construction](../experiment_2/protocol.mjs#L56-L72) uses one static product tree and four messages. [Advancing](../experiment_2/team.mjs#L81-L96) changes the visible request. This permits a later decision about an earlier proposal, but does not independently test discovery of newly arriving records.
- [Every lead](../experiment_2/team.mjs#L53-L65) receives shared tools, design and delivery rules. [Dex](../experiment_2/team.mjs#L182-L191) additionally replaces the lead. [V1.5](../v1_5/research.md) changes several instructions relative to [V1](../research/v1.md). These are workflow packages. A difference cannot be attributed to a single principle.
- [Ordering](../experiment_2/protocol.mjs#L35-L49) rotates method order but groups original before guided and default before early. [The queue](../experiment_2/queue.py#L47-L56) can stop on ordinary non-submission or limits. Those two choices could distort an incomplete study. No scored order effect was observed because no scored runs started.
- [Final grading](../experiment_2/run.mjs#L170-L184) checks for a design record and a passing added test. Neither establishes design quality or that the test detects the original defect. The [milestone marker](../experiment_2/team.mjs#L81-L96) records that a check was attempted on a revision. Store full versus targeted and pass versus fail separately.

### Concrete grading risk

[Lantern Rooms](../experiment_2/cases/R2/project/integrations/ledger/retention.md) requires rollback and propagation of a failed archive write. The [hidden test](../experiment_2/cases/R2/hidden/acceptance.py#L396-L411) creates that failure via Django’s per-record `post_save` signal. The pinned [Django implementation](../../.benchmarks/django-5.2.8/django/db/models/query.py#L747-L759) states bulk insertion skips that signal. A correct transactional implementation using a batch insert could miss the simulated fault and be marked wrong.

This is a source-level risk, not an observed failed trial. Before reuse, fail the actual database write, as in the [existing SQLite example](../experiment_2/cases/C1/hidden/acceptance.py#L282-L300), and validate both individual and batched correct implementations. Preserve a failing partial-write control. Keep the archived grader untouched.
