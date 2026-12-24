# Experiment 1 · Wave 2 · Original scenario files

The reproduced files below went to each original workflow. The six [plain Codex follow-ups](report.md) saw an empty file in the same place. [See which rules mattered](../../scenario_probe/README.md).

---

[M1 · SCENARIO.md](../../cases/M1/project/SCENARIO.md)

# Order support console

Support staff edit existing orders at `/support/pilotapp/order/<id>/change/`. The North site at `north.test` uses the `default` database. South at `south.test` uses `other`. Each store has its own staff, orders and admin history. IDs can coincide. A request must leave the other store and unrelated orders untouched.

## Editing rules

- Keep the existing Django admin forms, permissions, validation and redirect after Save. Operators can change the delivery note, shipping amount and items. The order reference and total are read-only. Creating and deleting orders remain disabled.
- Retain existing item identities on update, apply deletions, include additions and ignore blank extra rows. Total cents equal shipping plus the sum of quantity times unit cents for all remaining items. Removing the last item leaves only shipping.
- If validation fails, render the same form with errors and the submitted values, including changes to other rows and deletion selections. Leave the stored order, items and history unchanged.
- A successful edit includes one standard admin change entry. A failure anywhere during the save, including while recording history, must leave no partial changes. Unexpected exceptions still reach Django's normal error handling.
- For each successful edit, send one `Confirmation(store, order_id, total_cents)` through `pilotapp.confirmations.enqueue` after the store commits. Use the database alias and the total from that edit. If several edits commit together, send each in order. A failed or rolled-back edit sends nothing. A corrected submission is a new attempt.

The captured queue stands in for an external service. Only test setup and teardown may clear captured deliveries. Recovery from a queue outage and replay of a previously successful HTTP request are outside this change.

## Local checks

Use the supplied Django source checkout and its Python environment. Run from the checkout root.

```sh
python -m django test pilotapp --settings=pilotapp.settings
```

Tests create two temporary SQLite databases and their own synthetic data. Keep Django, this brief, the existing tests, settings, routing, URLs, schema and queue adapter intact. Make changes in `pilotapp/admin.py`, `pilotapp/checkout.py` or new application modules. Add regression tests in new `pilotapp/test_*.py` files.

---

[M2 · SCENARIO.md](../../cases/M2/project/SCENARIO.md)

# Store sales reports

Operations uses three read-only GET endpoints for the same store and business date. Use a numeric store ID and a calendar date in `YYYY-MM-DD` form.

| URL | Result |
| --- | --- |
| `/stores/{id}/sales/{day}/` | JSON object with `count`, `gross_cents`, `refund_cents`, `net_cents` and `tag_count` across the entire selection. |
| `/stores/{id}/sales/{day}/detail/` | JSON object with the one-based `page`, total matching sale `count` and `rows`. Use `?page=2` for the second page. Pages contain 25 rows except the last. |
| `/stores/{id}/sales/{day}/report.csv` | UTF-8 CSV attachment named `sales-{day}.csv`. Include the header and every matching detail row in the same order, regardless of `page`. |

## Ledger rules

- Count each paid sale at that store once on the calendar date of its sale in the store's IANA time zone. Keep full timestamp precision. The store may observe daylight saving time.
- Count all posted refunds against the original sale, including those posted on later dates. Pending refunds have no effect. Net is gross less posted refunds. A fully refunded sale stays on the report. All counts and money values are integers. All money uses cents.
- The optional `tag` parameter selects sales carrying that exact, case-sensitive tag. Omitting it or passing the empty string includes untagged sales. Each selected sale contributes all its tag assignments to `tag_count`, including when filtered.
- Detail and CSV rows have the same fields. CSV column order is `id,reference,sold_at,gross_cents,refund_cents,net_cents,tag_count`. Preserve the receipt reference verbatim. Render `sold_at` in the store's zone with the offset, using Python's `datetime.isoformat()` default precision.
- Sort by the instant of sale, newest first by default. Support `?order=oldest` and `?order=newest`. For ties use ascending sale ID in both orders.
- Page one of an empty day is valid. Return zero totals, an empty row list and a header-only export. Unknown stores, invalid dates and nonexistent detail pages return HTTP 404.

## Capacity and development

Budget at most **six SQL statements per successful request**, including store lookup and complete response generation. This applies separately to the summary, one detail page and the whole export, regardless of the number of sales or related rows. Keep reports read-only. The existing database schema, settings, URLs and public tests are fixed. Add regression tests in new `pilotapp/test_*.py` files.

The project runs from this Django checkout with its normal Python dependencies, IANA time zone data and in-memory SQLite. The public suite creates its own records. From the checkout root, use

```sh
python -m django test pilotapp --settings=pilotapp.settings
```

---

[M3 · SCENARIO.md](../../cases/M3/project/SCENARIO.md)

# Catalog upgrade

Each SQLite database serves a group of stores. The aliases `default` and
`other` can be at different releases and can use the same primary keys.
Operate on the chosen database only. Writers pause during a migration and
can resume at any committed release. Operators use Django's normal migration
commands in either direction. A restart after a completed release must be
safe, including when the requested target has already been reached.

## Client contracts

| Migration target | Catalog contract |
| --- | --- |
| `0001_initial` | Legacy clients read and write `code`. |
| `0002_expand` | Legacy clients still use `code`. A background copy to nullable `sku` stopped partway through. Some legacy clients edited codes after the copy. `code` remains authoritative throughout this release. |
| `0003_bridge` | Both readers are in service. Writers supply both names. Every item must have identical, non-null `code` and `sku` values. The database must reject inconsistent writes. |
| `0004_cutover` | Readers and writers use only `sku`. The database and Django model must agree on the final schema, with no `code` column. |

The first two releases have shipped. Keep their files unchanged. The last two
are drafts. Our deployment manifest accepts exactly these four migrations in
this order. Operators must be able to stop at either middle release on upgrade
or rollback.

Preserve the latest authoritative identifier exactly, including its case and
spacing, on every transition. Keep all item and stock IDs, other field values
and stock links intact. Writes made after a stop or after cutover must survive
the next transition, including a rollback. The temporary copy at `0002_expand`
can always be discarded.

Every release requires a non-null identifier. Each catalog's `store` value
defines the scope of uniqueness. The database must reject duplicate active
identifiers in the same store, including updates that unarchive an item.
Archived rows can share identifiers with each other or with active rows.
Different stores can reuse an identifier.

## Local checks

From the checkout root, use the in-memory SQLite settings. Each command starts
with fresh databases.

```sh
python -m django test pilotapp --settings=pilotapp.settings
python -m django makemigrations pilotapp --check --dry-run --settings=pilotapp.settings
```

Keep the final models, package initializers, settings and existing tests intact. Put additional regression tests
in separate `pilotapp/test_*.py` modules.
