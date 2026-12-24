# Independent participant reading

I read only the starter, successive updates and briefs returned by `cases.py --inputs` for these six missions. Stage numbers follow release order. I did not check dependency source, run trials or inspect grading material. The two places I would add examples first are the legacy recipe object in M01 and the live catalog events in M09.

## M01 and M02

`terminals/protocol.md`, `exchange/store.py` and `public/test_display.py` establish plant isolation, desk-only posting, desk/audit/chief reads, edition replay, atomic printing and legacy display. Denials precede work. Stage 2 `integrations/relay.md` gives relay-only draining and one commit per envelope. Stage 3 `records/recovery.md` gives chief-only restoration, edition zero, skipping existing tickets and per-page acknowledgement. Stage 4 `council/amendment.md` gives chief-only plant activation, one transaction, changed-card reprints and persistent rules for later arrivals. The workshops convey no early authorization.

### M01

1. `operations/mixing.md` and `integrations/mixing.json` show formula keys and row order, matching yields, rounding before merging, card fields and invalid paths. `public/test_display.py` still expects a label alone for a size-only preview.
2. `incidents/mixing.md` defines depth-first stock depletion for non-root manufactured items. “Net grams requested” suggests reporting only uncovered demand in `make`. One partially stocked example would settle that interpretation and show whether a fully covered item disappears.
3. `records/mixing.md` specifies the header, individual recipe rows, bins and scrap. **The exact recipe collection key is missing.** A single complete JSON image would establish that key, header spelling and the collection shape without requiring guesses.
4. The signed amendment limits the industrial credit to available reclaim or ten percent of aggregate gross purchase grams, rounded down. It preserves manufacturing and pre-mix rules. The unsigned draft supplies the earlier exclusion.

### M02

1. `operations/forecast.md` and `integrations/forecast.json` establish the calendar, packet and slot shapes, backlog, expiry and residual grams. Exact placement depends on the named pinned `ForecastLine.distribute` implementation. The packet supplies no worked distribution. Confirm participants can inspect that implementation or give a small uneven split.
2. `incidents/forecast.md` covers the latest revision, effective date precedence, execution window, exclusions and excess. A sample cancelled move would pin the literal state spelling if the integration accepts only one.
3. `records/forecast.md` names the legacy fields, offsets and already-netted demand. Keep spaces after the window available in the conversion.
4. The signed amendment allows only active express backlog at end plus one. The unchanged execution cutoff and distribution interval are explicit.

## M05 and M06

`operations/counter.md` and `partners/settlement-v2.md` supersede the starter's broad grant checks. Clerks and controllers submit, auditors may also read, and the internal worker rechecks the original submitter on waiting deliveries. A revoked grant leaves the job waiting. The protocol separates ticket identity, freshness, business errors and signed deltas. Stage 3 `operations/recovery.md` and stage 4 `operations/august-close.md` reserve import and restatement for controllers, each atomic per company call. Acceptance of frozen versions, conflicts, receipts, historical reads and later corrections are explicit. Signed terms apply to deliveries even before a bulk pass.

### M05

1. `partners/may-feed.md` and `sample-opening.json` describe the invoice and tax order. `exchange/source.py` and `public/test_desk.py` demonstrate a prepared-line levy and VAT result. The sheet names all three buckets.
2. `operations/june-incident.md` and `relay-retry.json` cover repeated rows, overdraws, rescission and retained-quantity tax recomputation. Stream-local note uniqueness is the natural reading. Specify its scope if reuse across references matters.
3. `partners/july-extract.md` and `july-tape.txt` give a complete example corresponding to the opening, including price and date conversion.
4. `committee/ratified.md` limits the waiver to June kitchen invoices and carries the revised VAT base through both sides of credits. No material missing calculation rule surfaced.

### M06

1. `partners/may-feed.md`, `sample-opening.json` and `exchange/source.py` establish residuals, filters, whole-line selection, both tie breaks and bucket names. The public ERP example covers second currency and payment states.
2. `operations/june-incident.md` defines all four changes and their rejection rules. `relay-retry.json` illustrates the hold body. Each change calls for a fresh selection.
3. `partners/july-extract.md` and `july-tape.txt` pin the gateway fields, codes, foreign null marker and row order.
4. `committee/ratified.md` removes only the count tie break for qualifying aid runs. **One boundary remains open.** Does an otherwise eligible overdue residual larger than the cap trigger the exception? The feed lists eligibility filters separately from selection, suggesting yes. Say so explicitly if this affects scoring.

## M09 and M10

`clients/terminal.md`, `exchange/office.py` and `exchange/store.py` establish site-first authorization, four viewing roles, clerk-only posts, per-member revisions, receipt identity and business order. Stage 2 `audit/clock-incident.md` adds inclusive historical reads and reviewer-only atomic corrections, with replay checked before expected revision. Stage 3 `records/transfer.md` gives archivist-only atomic pages and the exact position-zero journal body. If later corrections to imported `@` events matter, clarify whether “original active receipt IDs” includes that special receipt. Stage 4 `contracts/region.md` restricts reinterpretation to version 2 and exact `R-` members across history. Version 1 keeps ordinary terms.

### M09

1. `branches/catalog.md` gives final-code resolution, blocked aliases, single counting, rounding and sorted card rows. The public tests demonstrate display and unit conversion. **Only retirement has a literal event example.** Bare offer and redirect objects are plausible. Show one of each to rule out nested or tagged objects.
2. Replaying corrected operations in business order lets a batch repair chains while earlier cutoffs retain previous destinations. The February discount remains unsigned.
3. `records/catalog.md` maps every legacy field, including box units, two-place price text and tier. It inherits the live offer shape ambiguity.
4. The contract specifies trade eligibility per offer at 12 units, discount before rounding and matching alias amounts.

### M10

1. `branches/support.md` gives recognizable event objects, customer boundaries, case-local closure and reopening, group history and output ordering. `exchange/product.py` provides the origin-to-remedy lookup. Fully closed groups remain visible.
2. Replaying the corrected history resolves withdrawn joins while preserving earlier views. The unsigned workshop leaves mixed remedies allowed.
3. `records/support.md` names all filing fields and both type mappings. Position zero puts the recovered filing before existing references.
4. The contract adds remedy equality even for closed endpoints and expressly permits matching line and header remedies. No material missing domain rule surfaced.
