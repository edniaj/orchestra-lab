# M2 evaluator notes

**Authored only.** No tests or controls have run. Use disposable copies of Django 5.2.8 at `47fe39af56ecd0ad73b9c7562511015e96b91b80` with SQLite and IANA time zone data. Give leads the `project/` overlay and assigned materials. Keep these notes, `hidden/` and `reference/` outside their workspace.

## Controls

The starter uses different calendar boundaries across views. Its summary joins tag assignments and refunds in the same aggregation. Detail and CSV depend on incidental ordering for ties and request related data per sale. The proposed positive control replaces `pilotapp/reports.py` with a shared selection, separate totals, per-sale subqueries and explicit tie ordering.

Protect the supplied Django tree, evaluator files, `SCENARIO.md`, and the original `pilotapp/__init__.py`, `settings.py`, `models.py`, `urls.py` and `tests.py`. Allow changes to `pilotapp/reports.py`, `pilotapp/views.py` and new application or test modules.

## Verification plan

Once authorized, compare the starter and a separate copy with the `reference/` overlay. Both should pass the [public checks](project/SCENARIO.md#capacity-and-development) for a UTC receipt, filtering, CSV and errors. For independent evaluation, copy `hidden/acceptance.py` into `acceptance_suite/` with an empty `__init__.py` and use the checkout root.

```sh
python -m django test acceptance_suite.acceptance --settings=pilotapp.settings
```

Require targeted failures on the starter and a clean reference before freezing. The ledger classifies each UTC instant by its converted local date and sums original entries independently of ORM results. Checks cover both New York clock changes, fractional offsets, adjacent midnights, store isolation, empty days, equal amounts, posted and pending refunds, filtered tags, CSV quoting, stable pages in both orders and read-only behavior.

Every graded success has a six-statement ceiling through response consumption. The scale check emits `METRIC` JSON for each summary, first page and complete export with one sale, 401 sales and 401 sales carrying 12 tags each. Each sale has two refunds. The observations record SQL counts and elapsed nanoseconds separately. Elapsed time includes the in-process client and counter overhead. It is descriptive and carries no pass threshold.
