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
