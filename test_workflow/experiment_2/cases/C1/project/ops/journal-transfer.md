# JD-14 · Old depot journal transfer

The paper ledger and its stock snapshots were reconciled before conversion. The archive installer preserves canonical v1 packets and their line spans. All imported events are applied, with no missing physical movements. A bin's current priority can differ from the original rank. The old invoice machine sent all original mail. The reporting index may be empty or partially restored. Live traffic may already have continued on the same order and future packets may still be waiting.

The page worker calls repair.restore(shop, ref, after=0, limit=100). The caller passes a nonnegative exclusive sequence and positive page size. Process at most that many **applied packets** by sequence, including ordinary cancellations and existing documents. Return {"after": last_processed_sequence, "created": inserted_document_count}. Keep the supplied after value on an empty page. A previous page may be missing. Reconstruct historical terms from the packet prefix and pricing spans, independent of current closing counters, previous index coverage and timestamp order. Honor approved retrospective concessions.

Write missing documents as archived=True and sent=True without contacting the gateway. Preserve every existing matching row, including its key and both delivery flags. A differing goods, tax or freight amount, or a document attached to a non-billable cancellation, is a repair.Mismatch. Abort the entire current page, preserve pre-existing rows and let the caller see the exception. Do not change a packet, cursor, stock row, movement or order during restoration. No update is requested for an incomplete physical journal.

In the Lighthouse transfer, each movement tuple carries hold key, first ordinal and length.
