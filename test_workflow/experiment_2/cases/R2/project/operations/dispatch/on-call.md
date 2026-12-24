# Room broker • shift notes

Room controllers subscribe by network and room. Each affected room gets one wakeup for a revision. drops carries the keys leaving that room. refresh carries all changed keys now in that room, including an in-place correction. Use the archive's ordering within each list. No private destination details go to the previous room.

We provision the Wakeup rows inside the desk transaction with zero attempts. They share the ledger's commit. The post-commit job calls alerts.drain(network_id) on new work, including work queued while offline. Staff can invoke the same job for recovery. Never dispatch a call that might still roll back. Receipts on replay and edits with no visible changes don't schedule another drain.

There is one dispatcher per network. Visit undelivered rows in revision order, room code ascending for a tie. Increment attempts for every offer and mark successful deliveries. Keep the rows for reconciliation. BrokerOffline leaves the row pending and stops later deliveries to that room for this pass only. The desk still gets its receipt. Offered messages carry the data at edit time even when two edits share a commit. A future broker process crash between remote acceptance and recording delivery is outside our in-process guarantee.
