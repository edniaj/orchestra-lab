# Depot runner

Receipt reconciliation and all copy records commit together. When a complete render commits, its own copies get a first pass immediately, stopping at an outage or a screening hold. No request sends anything to the depot before the caller's outer commit. A replay doesn't wake delivery. Review messages are recorded for the next scheduled pass.

A regular pass has a budget of transport calls. Pick the next eligible position across the studio by fewest tries on that position, earliest finish, job code, then run number, ascending. Reconsider the heads on each call. Skip the rest of a failed reel for that pass and keep moving. A hold on an index costs no calls. Return the count of acknowledgements.

Persist opened on first attempt and count every try before transport so a stopped supervisor can resume. A returned acknowledgement sets confirmed at the pass tick. Offline is retryable. Unexpected transport errors stop the pass and remain visible. There is only one sender at a time. Morning reports include confirmed bytes only.
