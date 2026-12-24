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
