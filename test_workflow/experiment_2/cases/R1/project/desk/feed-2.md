# Partner archive · feed 2.3

The relay passes a finite list of JSON objects. The existing decoder defines the exact envelope, field sets, text grammar, decimal limits, positive integer sequence range and permitted kinds. Reject a malformed record as `feeds.Rejected`. Neither extra application fields nor a value on a withdrawal can be archived. The optional hold timestamp, if present, has the same offset and precision requirements as the two clocks. All clocks are independent. A release may be on file ahead of its publication, under embargo, or delivered after both. The service covers dates from 2000 onward.

| Channel | Source | Identity within a source, before sequence |
| --- | --- | --- |
| estimate | A partner code from the desk registry | Company, canonical fiscal period and metric |
| actual | issuer | Same dimensions as an estimate, in a separate channel |
| fix | close | Ordered currency pair and effective UTC day |

Every channel accepts positive, non-contiguous revisions in any delivery order. Each slot adds the sequence to that identity. A withdrawal reserves its own slot. An archive ID names exactly one original packet across the entire installation, including fixes. A provider cannot replace a slot with a different ID. Incoming JSON equality ignores object field order alone. Neither alternate notation for a period nor a different spelling of an instant makes an altered payload an exact retry. Preserve the supplied JSON alongside the normalized lookup fields.

The exact success response has integer fields `inserted` and `replayed`. Count each input once, including identical retries in the same batch. An empty batch is valid. On a content conflict or validation failure reject the entire batch, even after a valid first row. A successful nested import remains subject to the caller's surrounding transaction.

## Desk denominations

Use the workbook's factors in `metrics.py`. Monetary measures require one of the currencies in the issuer master. A margin is dimensionless and carries the literal currency marker `-`. Withdrawals omit all three reading fields. Zero and negative readings are valid. Conversion factors are strictly positive. A missing fix does not invalidate an import.

The reconciliation query looks up study records by ticker, fiscal name and metric. For a fix it reads `instrument` as concatenated base then quote (for example EURCAD), `bucket` as ISO day and `measure` as `fx`. Those persisted keys and the shared table constraints must survive the upgrade.
