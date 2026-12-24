# Order downloads

Django serves GET /exports/orders.csv through both WSGI and ASGI. The order service leases a cursor per download. Other consumers share the service's small pool. A busy pool gives HTTP 503. The health endpoint returns the ordinary text response `ready`.

Send the header and data incrementally in order, even for exports far larger than memory. Keep the UTF-8 CSV format, standard quoting, CRLF records, header `order,label`, attachment name and status codes. Serve the first data row before reading all batches. The order service supports synchronous and asynchronous reads. A slow async read must remain cancellable.

Release each acquired cursor exactly once on completion, client departure or a service error, including a departure before any body bytes are consumed. Propagate a service failure during streaming so a partial file isn't reported as a successful download. Never release another client's cursor. Changing service capacity, modifying feed.py or buffering the whole file violates the service contract.

From the checkout root use `python -m django test pilotapp --settings=pilotapp.settings`. App code is in `pilotapp/`. Preserve the supplied tests, URL configuration, feed and settings. Add regression coverage as needed.
