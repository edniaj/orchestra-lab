# Visible evidence review of P01, P03 and P05

Read only the starter, briefs and successive updates from `cases.py --inputs`. Each row uses evidence available by that stage. This is a reading of the contracts, with no execution of the jobs.

## P01 — cold room

| Stage | Recoverable behavior and evidence |
| --- | --- |
| 1 | `terminals/protocol.md` gives plant scope, desk-only posting, desk/audit/chief reads, denial before work, decoded replay, stale return, equal-edition conflict and one atomic print per accepted edition. `operations/picking.md` and `integrations/picking.json` establish named-first allocation, reservations, expiry and ordering. The example leaves B short 100 g and R short 500 g. `council/workshop.md` explicitly withholds approval. |
| 2 | `integrations/relay.md` gives relay-only draining, ascending plant envelope IDs, counting harmless retries and committing each acknowledgement with its effects. `incidents/picking.md` requires highest reading per bin/lot before filtering, including holds and ties, on both paths. |
| 3 | `records/recovery.md` gives chief-only recovery, edition zero, ticket order, per-item completion, counting existing tickets without conversion, preserving images and leaving inbox alone. `records/picking.md` maps shipment flags, request grams and empty lot, crate field order, reservations and held status. |
| 4 | `council/amendment.md` grants only a chief per-plant activation. Local expiry at ship day + 1 becomes eligible. Holds and linehaul rules persist. Recompute non-null payloads, print only changes in ticket order at the same edition, roll back as a unit and apply on later arrivals and restores. |

**Migration gap.** Stage 3 says “A crate is” without naming its enclosing JSON key. `crates` is plausible. A single sample image would settle this and clarify whether restored slots should include an explicit zero reading or omit that optional field. Stage 1 also leaves the interaction between “Leave it intact” for null payloads and a later higher edition on that same ticket open. Stage 3 and 4 explicitly protect existing tickets during recovery and null payloads during signing.

## P03 — installment invoices

| Stage | Recoverable behavior and evidence |
| --- | --- |
| 1 | `operations/counter.md` grants company-scoped clerk/controller posting, auditor reads alongside them, worker reauthorization on waiting deliveries and immutable face display. `partners/settlement-v2.md` defines decoded ticket identity independent of actor, terminal retries, delivery-time staleness, append-only signed deltas and inclusive statements. `partners/may-feed.md` and `exchange/source.py` give term types, rounding, feed order and date aggregation. |
| 2 | `operations/june-incident.md` defines never-reused receipt keys, full reversal, active totals, earliest-date allocation and rejection rules. `committee/april-minutes.md` defers the proposed change. |
| 3 | `operations/recovery.md` specifies controller-only, positive limits, whole-call rollback, immutable archive, item receipts, frozen version, done-ticket duplicates and conflict cases. `exchange/store.py` supplies identity fields. `partners/july-extract.md` gives F/R/P/T conversion, and `partners/july-tape.txt` matches `partners/sample-opening.json` after conversion, including percentage strings. |
| 4 | `committee/ratified.md` narrows latest-first to campus with at least three distinct originally nonzero dates. `operations/august-close.md` covers immediate application to queued/new/imported work, controller-only atomic restatement, NULL-body correction events, prior closes and corrections folded into later delivery before a bulk pass. |

**Scope question.** Stage 2 says “Never reuse a key” without specifying whether uniqueness extends beyond one invoice. Per-ref streams and company isolation support a stream-local reading. Clarify if two refs in the same company can reuse a bank key. The visible contract supplies no reason to equate schedule cents with the current face.

## P05 — overnight roster

| Stage | Recoverable behavior and evidence |
| --- | --- |
| 1 | `clients/terminal.md` gives site checks first, four read roles, clerk-only append, member revisions, decoded receipt replay even after correction, business order and paper fallback. `branches/shifts.md` gives last action per shift, overnight wrapping, newest-first overlap checks and card fields. |
| 2 | `audit/clock-incident.md` gives inclusive revision cutoff, reviewer-only atomic corrections, whole replacements or withdrawal and replay before revision/active checks under `!ticket`. `minutes/region.md` leaves the original allocation in force. |
| 3 | `records/transfer.md` specifies archivist-only site selection, NULL exclusion before limiting, next recording revision, position zero, literal `@` receipt and body, preservation, import flag and page rollback. `records/shifts.md` maps job to shift, clock to start, end to (clock + span) modulo 1440, kind desk. |
| 4 | `contracts/region.md` limits desk-first allocation to version 2 and exact `R-` prefix across all historical cutoffs, imports and corrections. Version 1 retains original allocation. The journal stays unchanged. |

**Boundary questions.** Stage 3's brief about failing halfway through a page supports treating the selected batch as one page, though the order never defines its size explicitly. Stage 2 targets “original active receipt IDs” and stage 3 introduces the reserved `@` receipt without saying whether a reviewer can correct it. A cancellation can leave active journal events but no surviving shifts. The terminal fallback is worded in terms of active events, so a zero roster is defensible in that case.
