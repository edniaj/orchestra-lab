# Subscriber archive · contract v3

Each board has its own sequence of issued copies. A valid board name matches the publishing job's existing ASCII pattern. Supply a finite list of canonical coverage keys. Duplicate entries select the same cell once. The empty list closes out the board for that cut. Use the existing manifest fields and store the complete manifest in the shared edition table.

| Field | Meaning |
| --- | --- |
| board, number, as_of | Board name, one-based consecutive edition within board, normalized UTC cut |
| rows | Full comparison cards sorted by ascending key |
| changed | Sorted keys added or materially changed since the immediately preceding edition of this board. Every first-edition key is new. |
| removed | Sorted keys missing since that edition. Reappearing coverage counts as added. |

A card's `as_of` alone may advance without a material change. Compare every other **published** card field, including evidence and exclusions, even when the rounded numbers tie. Always issue an edition for a new, later cut, even when both lists are empty.

A previously issued cut and the same set of keys return the stored manifest exactly, including after later editions or history repairs. Compare cuts as instants. A changed selection at an already issued cut or a new cut earlier than the newest one is an error. Raise `ValueError`, as for invalid inputs. Never consume an edition number on failure. The local publishing queue serializes requests. Save each publication atomically on the caller's connection.

## Downstream transport

The existing CSV renderer is the subscribed format. Serve the saved rows as they were at issuance, including nulls as empty scalar fields and compact sorted-key JSON for the three lists. Preserve header order, UTF-8, CRLF, attachment naming, and GET-only reader behavior. The historical URL remains valid after later editions.

## Capacity note from operations

One scheduled list covers every issuer and metric. SQLite traces may show at most **eight SELECT statements** for a fresh call to `publish`, including board history and all card calculations. Treat transaction control and writes separately. A download may use at most two SELECTs. Unrelated companies' study packets must stay out of the working set. Do not retain event or edition state in process globals between calls.
