# Relay break and recovery · minute 19-B

The August replay rehearsal used a dead-letter table. Every late message was resent by hand. The October proposal to wait for the following nightly import would leave a repaired gap open during the driver's shift.

**Accepted 20 November.** Persist each valid future packet in the existing journal. A waiting packet reserves both the event key and the sequence, nothing else. Filling the next slot applies that packet and drains the contiguous waiting suffix before replying. A single intake call and any suffix it releases share one transaction. Waiting across separate service processes must work.

If the just-submitted next packet breaks a business rule, use the service error response and keep the gap available. If an already waiting packet fails as it reaches the front, drop only that packet, release both identities and report its event identifier in dropped on the successful response that exposed it. Stop at that hole. Keep the successful prefix, any later queue and all earlier state. An operator can now submit a correction. Never let an earlier line on the rejected pallet leak through.

An unexpected write failure is a system error. Let it escape and undo the entire call, restoring the old wait list as well. Our ordering guarantee is a serial writer per shop. This agreement does not promise a distributed lock between independent writers.
