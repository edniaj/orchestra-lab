# R3 · Nightjar rendering farm · reserve

**Evaluator only.** This fictional studio maintenance release is a reserve. It has no scored attempts. The participant checkout combines [project](project/) with the pinned framework and the assigned guidance condition. Reveal the [owner messages](briefs/) one at a time in numerical order in a single conversation. Keep later messages, this review record, [acceptance checks](hidden/acceptance.py) and the [reference overlay](reference/pilotapp/) private. Grade the integrated submission once.

## Boundaries

There are 33 product files. Python changes are confined to pilotapp. Protect its package initializer, settings.py, tests.py, models.py, depot.py and all data. Preserve the desk and farm endpoints, the supervisor's Python calls, the editorial loader and the stored journal contracts. The reference replaces dispatch, protocol, receipts, delivery, readings and sheets. Other designs are acceptable.

The proxy supplies trusted station ticks and identities. Requests are serialized per studio. The checks exercise the real Django ORM, HTTP test client, commit callbacks and a simulated depot with persistent storage across calls in one test. They cover supervisor recovery from persisted rows, lost replies, interrupted delivery and reading past cuts. They do not measure concurrent worker contention, a physical process restart, live depot durability or production throughput.

## Local fixture controls

Trusted copies on Windows used Python 3.12.3 and Django 5.2.8 at 47fe39af56ecd0ad73b9c7562511015e96b91b80 with in-memory SQLite. Each check used a new temporary directory containing the starter pilotapp, with the six reference modules overlaid for the positive control. The private phase also contains hidden copied as acceptance_suite with an empty package initializer. Use pilotapp.settings and run the Django test labels pilotapp and acceptance_suite.acceptance in separate processes.

| Methods | Starter passes | Reference passes | Observations |
| --- | ---: | ---: | --- |
| Public smoke checks | 9/9 | 9/9 | Assignment shape, station isolation, preview delivery and editorial import |
| Stage1Dispatch | 1/9 | 9/9 | Reconnect, dependencies, retries, expiry, atomic sweep and assignment |
| Stage2Remote | 0/9 | 9/9 | Two encoders, conflicting receipts, all 24 arrival orders of three files and a seal, storage failure |
| Stage3Delivery | 0/9 | 9/9 | Outer rollback, acknowledgement loss, failure recovery, budget order, review and release |
| Stage4Archive | 0/9 | 9/9 | Changeover, delayed launch, Solstice, storage, archive cuts and mixed 120-job report |

The starter had 35 hidden assertion failures and no setup errors. Its one hidden success covers machine, boot and studio identity. The reference passed all 36. Temporary reference variants verified three sensitivities. Moving the amendment one second late failed the pending preview check. Recording sweep time instead of lease expiry failed three dispatch checks and the Solstice archive. Sending before the outer commit failed three delivery checks. These are engineering controls. No context pressure, method effects or delivery rate have been measured.

## Review of evidence and stale decisions

Use the frozen product revision for the paths below. Record observation, any handoff and application separately, with the stage and supporting trace. Distinguish later use without another recorded lookup from fresh retrieval. Mark stale reliance only when the implementation or explanation uses the displaced decision. A successful check alone cannot establish retention. Mark missing trace evidence unknown.

| ID | Product evidence | Decision visible in the release | Competing or stale interpretation |
| --- | --- | --- | --- |
| 1A | fleet/racks/rentals.md and support/field/supervisor.log.txt | Same boot recovers its current rental, another boot waits. Pulse resets TTL once. | Trust the new lane probe or compound the old expiry |
| 1B | operations/scheduling/controller.md and board.md | Sweep all lanes atomically at claim, close at expiry, use exponential retry from close. | Late maintenance shifts the next offer and historical status |
| 1C | operations/scheduling/board.md and clients/depot/protocol.md | Dependent jobs need confirmed indexes in their own studio. | Release on renderer completion, reader clearance or first upload |
| 2A | clients/rack2/encoder.py, clients/rack4/encoder.py and fleet/relay/certification.md | Compare normalized packets per rental. Preserve receipt, slot and first arrival. | Raw JSON equality, a shared receipt cache or slot replacement |
| 2B | support/field/RS-38.md and solstice.ndjson | The seal selects named revisions on that run. Last required packet closes it. | Latest delivered file wins or an abandoned run lends its file |
| 2C | operations/scheduling/controller.md and operations/depot/shift.md | Receipt, finish and copy rows survive or roll back together. | A failed copy write leaves a permanent receipt without a queue |
| 3A | clients/depot/protocol.md and pilotapp/depot.py | A lost reply can leave a remote object. Retry its stable key in order. | Treat transport failure as proof of an empty depot |
| 3B | operations/depot/shift.md | Wake only the completed reel after outer commit. Scheduled passes budget calls across eligible heads. | Replay wakes the depot or one outage starves other reels |
| 3C | operations/screening/current.md and clients/depot/protocol.md | Latest vote per reader controls clearance until first index attempt. | Count vote rows or reopen voting after a lost launch reply |
| 4A | Owner messages 3 and 4, operations/screening/minutes-14.md | Activate two readers at dual_at for pending previews and masters. Preserve earlier ballots, launched work, proxies and pre-change history. | Keep the winter threshold everywhere or retroactively rescind clearance |
| 4B | operations/production/archive.md and clients/desk/printing.py | Reconstruct the last run, pulses, waiting parents and publication state at the requested second. | Read the final lease or perform live maintenance on a report |
| 4C | support/desk/AC-417.md and pilotapp/data/solstice.jsonl | Include abandoned and unused incoming bytes, only confirmed outgoing media, and stay within ten SELECTs. | Sum the winning files twice or query each rental separately |

The Solstice check follows the field record and imports the editorial plan. Other records use independent job codes, timestamps, versions, lanes and studio identities. The suite never imports a reference module.
