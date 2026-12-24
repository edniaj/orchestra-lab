# What changed when the scenario was blank?

**All six plain Codex attempts passed every fixed public test. None passed the full hidden suite.** Of those six, four have a same-task, same-setting control. Those four passed with the complete specification. The two other conditions, M1 early and M2 default, have no matching original attempt.

[All three original scenario files](../results/scenario_probe/original-specs.md) · [Rankings with the new plain Codex rows](../results/scenario_probe/report.md) · [Raw measurements](../results/scenario_probe/raw_results.csv) · [Audit](../results/scenario_probe/audit.csv) · [Evidence](../results/scenario_probe/evidence.zip)

## Three failures worth distinguishing

| Mission | What the two runs did | What the agent could have discovered |
| --- | --- | --- |
| Order edits | Each sent 1,228 cents twice when two edits committed together. The required sequence was 1,439 then 1,228. Both passed 9/10 hidden methods. | The [starter callback](../cases/M1/project/pilotapp/checkout.py) rereads the last saved total at commit time. The possibility of losing an intermediate amount is visible. The [per-edit delivery requirement](../cases/M1/project/SCENARIO.md) makes the intended behavior explicit. |
| Sales reports | Both broke timestamp ties by descending sale ID in newest-first results. That changed page boundaries and CSV order. Both passed 4/6 hidden methods. | [The starter](../cases/M2/project/pilotapp/reports.py) lacked a secondary ordering rule. The [supplied checks](../cases/M2/project/pilotapp/tests.py) did not decide ties. [The specification](../cases/M2/project/SCENARIO.md) required ascending IDs in either direction. Both choices are deterministic. Only one matches this product’s convention. |
| Schema migration | Early allowed a missing SKU at the intermediate release. Default allowed disagreeing code and SKU values. Each violated the same intermediate contract in three upgrade or rollback contexts and passed 3/6 hidden methods. | [The draft](../cases/M3/project/pilotapp/migrations/0003_bridge.py) already made SKU non-null. The [public test](../cases/M3/project/pilotapp/tests.py) skips that intermediate contract. The [full specification](../cases/M3/project/SCENARIO.md) explicitly requires the database to reject disagreeing writes while both fields exist. |

One issue can fail several tests or subtests. Count independent delivery attempts separately from individual checks. The sales-report example shows why guessing an unstated rule can fail even if the implementation is internally consistent.

## What this comparison supports

The original plain Codex condition had no added repository map. It still had the product specification, just like every other workflow. These later attempts kept the original prompt asking the agent to read `SCENARIO.md` and presented a zero-byte file to the lead and any helpers. The [launcher](run.mjs) applies that edit in the agent’s read-only file map before any read or search. The canonical checkout, public checks and private grader stay intact. Every lead opened the empty file. The [analysis](compare.py) verifies packet identity, file reads, isolated sessions, tool records, test identity and token counts.

In the six-run follow-up, only the new plain Codex rows lost the specification. Their illustrative ranks use different available information from the other workflows. That limits conclusions about the relative merits of each workflow. The runs happened later, with one attempt per condition. The original 40-run record is preserved. For a new comparison, give every workflow access to the same underlying product decisions and vary how easy they are to locate.

The [archive](../results/scenario_probe/evidence.zip) contains 325 files plus its checksum list. Rebuild using `compare.py NEW_DIRECTORY EVIDENCE_ZIP` from this project. The original Windows host path is part of the recorded launcher fingerprint. A relocated checkout can pass the original runner directory as a file URL via `--runner-uri`.

## Final V1.5 check

[Four migration attempts](../results/migration/report.md) compare default compaction, high effort and no repository map. The [V1.5 follow-up](v15.mjs) gave its lead and two helpers the same empty file as plain Codex. Each workflow passed both original public tests in both conditions. With the specification, each passed all six hidden tests.

With the empty file, both workflows copied existing values and required both fields during migration 0003. Neither enforced equality on subsequent writes. The [same assertion](../cases/M3/hidden/acceptance.py#L171-L172) attempted to create an item with `code="B-5"` and `sku="B-6"`. The database accepted it. That single mistake appeared after a partial copy, an interrupted upgrade on the second database and a rollback. Both scored 3/6 hidden methods.

The [specification](../cases/M3/project/SCENARIO.md) explicitly requires rejecting mismatches. The supplied [draft](../cases/M3/project/pilotapp/migrations/0003_bridge.py) and [public test](../cases/M3/project/pilotapp/tests.py) do not enforce that decision. All four leads stayed below 9% and no compaction occurred. This comparison cannot establish a benefit from compaction or a ranking for recovering undocumented requirements.

Rebuild the [V1.5 evidence](../results/migration/evidence.zip) comparison on the original host with `python migration.py NEW_DIRECTORY EVIDENCE_ZIP` from this directory. It verifies all 47 archived attempts before producing the four rows.
