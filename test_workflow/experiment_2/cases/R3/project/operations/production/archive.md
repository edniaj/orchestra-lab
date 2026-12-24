# Call sheets · production archive

The desk sends the desired second in X-Tick. Include everything through the end of that second. Print one row per submitted job in ascending job code. Number is the latest run begun by then, zero before first assignment. List missing and unpublished direct parents in waiting, sorted by code.

A job without a run shows blocked while waiting and ready otherwise. A live run shows running with wake equal to its expiry at that moment. For a fault or loss, show exhausted if there are no more runs. Otherwise show retry with wake equal to the first eligible second, then ready from that second. When a station is asleep the archive still reflects contractual expiry. Other states leave wake null.

For completed work show copying until all files are acknowledged. Then show review if screening stands in the way and publishing while waiting for index acknowledgement. The delivered state is public. The desk never advances timers, takes votes or contacts the depot when printing.
