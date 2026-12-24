# M1 evaluator notes

**Authored only.** Neither control nor any check has run. Use disposable copies of Django 5.2.8 at `47fe39af56ecd0ad73b9c7562511015e96b91b80`. Give leads only the `project/` overlay, ticket and assigned materials. Keep this file, `hidden/` and `reference/` separate.

## Controls

- The starter records an edit while preparing the parent form. A rejected inline can persist a changed total and trigger a confirmation. Sending through the default connection can expose an uncommitted South order. Reading the order at dispatch can merge distinct totals.
- Overlay `reference/` onto a separate copy of the starter for the positive control. It leaves validation and transaction scope with Django admin, prices the saved items and schedules an immutable message on the order's database.
- Before using results, establish that both controls pass the public suite, the starter fails the targeted hidden checks and the reference passes all checks. Record actual failures and setup problems separately.

## Checks

Use the [public command](project/SCENARIO.md#local-checks) in a clean copy. For independent grading add an empty `acceptance_suite/__init__.py` and copy `hidden/acceptance.py` to `acceptance_suite/acceptance.py`. From the checkout root use the same interpreter.

```sh
python -m django test acceptance_suite.acceptance --settings=pilotapp.settings
```

The public suite covers authentication, store selection, parent validation and an ordinary North edit. The independent suite posts real admin forms with overlapping IDs, compares both databases and checks SQLite change counts on the untouched connection. It covers mixed row changes, invalid and incomplete submissions, corrected retries, a raised history error, nested rollback, multiple edits in one commit and independent commits across stores. These checks cover local SQLite transactions and the captured queue. They make no durability or concurrent delivery claims.

Protect `SCENARIO.md`, `pilotapp/__init__.py`, `pilotapp/settings.py`, `pilotapp/routing.py`, `pilotapp/urls.py`, `pilotapp/models.py`, `pilotapp/confirmations.py`, `pilotapp/tests.py`, the supplied Django tree and evaluator files. Accept application changes to `pilotapp/admin.py`, `pilotapp/checkout.py` and new application or test modules. Preserve task-local design and evidence separately.
