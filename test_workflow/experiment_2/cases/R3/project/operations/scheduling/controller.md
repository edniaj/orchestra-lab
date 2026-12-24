# Station maintenance

The supervisor normally runs dispatch.sweep(studio, at) every five seconds. It returns the number of running leases closed as lost. A delayed sweep still records the contractual expiry as ended. Repeated sweeps are harmless. Claim runs this same housekeeping for the entire studio before answering, including on a boot mismatch. A pulse, receipt or desk query doesn't run maintenance.

Each request is one database unit, including automatic maintenance. If an allocation fails, leave the sweep available to the next supervisor. A storage error reaches the station's retry handler. HTTP 400 and 409 are permanent failures.

The maintenance loop also calls delivery.flush(studio, at, budget) outside database transactions. It can restart with a different budget or pick up another studio on the next wake.
