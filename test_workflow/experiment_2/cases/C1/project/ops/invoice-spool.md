# Invoice spool · operational agreement

Stock, journal, cursor and any Document are committed together. Queue a call to courier.publish with the immutable Advice fields for each **new live** document, in applied order. The gateway accepts the shop, order and event tuple as its delivery identity. It cannot participate in our database transaction. Do not expose an invoice outside the outermost transaction before it commits. Duplicating a scan is never an instruction to retry mail.

The in-process courier can raise Unavailable before acceptance. Leave the document pending. Let the receiving process finish successfully and continue trying the other documents. Mark sent only after successful publication. The existing billing.retry(shop, limit=100) worker attempts at most limit pending live documents in increasing database identity, continuing on a gateway outage and returning the number delivered by this call. Never send an archived row. A retry after success does nothing.

The sender and retry worker are serialized in this deployment. The gateway handles ambiguous transport acknowledgements by delivery identity. Cross-process crash simulation and a new broker are outside this agreement.
