# WI-17 · Packing and short shipment
Signed 11 November by Dispatch and Stock Control. Replaces the one-crate pilot for the winter peak.

**Where a unit belongs.** The order line is the picking identity. The same SKU can appear again at a different promotion. Checkout sets aside whole units in successive holds. Its rank is the original picking order, even after the depot rota changes. A gap in rank is ordinary when the checkout skipped an empty shelf. We keep an ordinal across the entire line, starting at zero, so the invoice office can trace a serial to a price.

**Shipping.** Drivers take the first remaining units in picking order. They can cross a depot boundary. Reduce physical and held stock. Never borrow from another line or later sale, even for the same shop. A unit sent away remains dispatched for the life of the line.

**Shorts and cancellations.** Release from the far end of the same line. Leave on-hand units in place and reduce the reservation. Earlier picks stay with the next driver. A closed line has no units left between its sent head and cancelled tail.

**Packing slip.** Journal one Movement per touched hold per scan, using the original line ordinal of the first unit in the span and its positive length. Record cancellations too. Keep the line and hold totals in step. Business rejects leave all rows as they were before the scan, including packet, line and bin. The next correct scan may reuse its identifiers. A database error must surface to the owning transaction.

**Support.** The service desk reads the original line quantities, including cancelled units. Their status vocabulary and amount-due calculation remain the ones in the portal. Never reopen a reservation to handle a return.
