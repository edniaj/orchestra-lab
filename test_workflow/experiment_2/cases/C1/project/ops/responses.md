# Service logbook · operator display mapping

Both the HTTP handler and the Python service return this mapping. The latter returns a pair of integer status code and response dictionary. The night import yields one result per input envelope in order. The shift supervisor can roll back the enclosing transaction.

| Status | Body |
| --- | --- |
| 201 | status applied, cursor, dropped |
| 202 | status waiting, cursor, dropped |
| 200 | status duplicate, cursor, dropped |
| 400 | {"error":"invalid"} for malformed body, unsupported version, label or wire type |
| 404 | {"error":"unknown"} for an unknown shop/order pair |
| 409 | {"error":"line"} for a line outside the order |
| 409 | {"error":"sequence"} for a different occupant of the same revision |
| 409 | {"error":"conflict"} for reused event identity with changed content |
| 409 | {"error":"quantity"} for overdraw |
| 409 | {"error":"source"} for bad dispatch link |

Use the order's committed contiguous cursor **after** processing and a list of dropped identifiers (usually empty). A byte-equivalent or normalized duplicate is always 200, including repeats while waiting. It returns the current cursor. Conflict takes precedence over a sequence collision. Reject bad structure and unknown lines before storing future work. Resolve source and available quantity only as their revision comes due. Field names and error bodies feed fixed till firmware.
