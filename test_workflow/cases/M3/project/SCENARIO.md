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
