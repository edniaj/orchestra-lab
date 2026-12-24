# Audit extract · revision 3

Revision 1 was an internal UTC view of messages marked sent. In revision 2 the export clock was the day the mail room saw a message. Neither can reconcile a converted store. Revision 3 is the finance handoff when the winter close activates.

Use the existing GET finance path and the existing statements.render(store, day) bytes API. Include every indexed document on an applied packet for that shop whose capture instant falls on the supplied shop-local calendar day, using Shop.zone. Include pending and archived documents. Leave out waiting work. Midnight belongs to the new day. The long Sunday includes both occurrences of the repeated hour.

Keep the v1 column sequence and attachment headers. Use UTF-8 and comma-separated records with CRLF terminators. Render issued in the shop's zone using datetime.isoformat() with its offset, and retain the signed amounts in minor units. Sort by instant ascending, then by order code in case-sensitive ascending order and numeric sequence. No blank totals or extra footer. The support dashboard depends on a header even on empty days.

One HTTP request must use at most four SQL statements regardless of document count. The service has a query budget for shop resolution, the index and two spare lookups. Only this download has that ceiling.
