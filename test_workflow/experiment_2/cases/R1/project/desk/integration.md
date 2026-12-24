# Embedded reader · compatibility notice

The back office submits decoded packet lists directly to `feeds.ingest`. A notebook requests a live sheet with `consensus.expectations(key, at)` and a dated comparison with `outcomes.comparison(key, at)`. Publishing jobs call `boards.publish(board, keys, at)`. All three readers take times in the offset-aware text format of the clock adapter. Cards and manifests use its UTC output format.

Public keys are canonical `ticker/fiscal/metric` strings, for example `NIM/FY27Q1/sales`. Invalid cuts or coverage raise `ValueError` at those Python boundaries. The web adapter returns 404 for a missing card parameter, invalid coverage, invalid time or absent edition. Subscriber reads never write data.

Example URLs

- `GET /cards/NIM/FY27Q1/sales/?at=2026-04-17T14:00:00Z`
- `GET /archive/morning/1.csv`

The embedded deployment retains its database tables during upgrades. External reconciliation jobs read those tables directly and the notebook expects its existing dictionary keys. Keep the registered routes and service signatures compatible.
