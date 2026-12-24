# Bridge · depot relay

## 2.0 draft, withdrawn 4 November

Replay matching used the depot message number alone and the gateway treated sequence gaps as transport errors. A pallet scan carried a local clock and a list of independent rows. Two depots issued the same number and an overnight failover changed row order. See SH-91 for the collision.

## 2.1 release candidate, partner certified 17 November

Once enabled, this profile uses integer v=2. No new route. Its mandatory mapping to the handheld ledger follows.

| Bridge | Handheld |
| --- | --- |
| message | id |
| revision | seq |
| occurred | at |
| kind | despatched → ship, released → cancel, received → return with the receipt extension |
| items | list of ref and units pairs corresponding to line and qty |
| shipment | receipt source only |
| quality | receipt only, A → restock and B → quarantine |

Packing robots may emit several rows for the same line in one pallet. Combine them. The handheld limit on quantity also applies to the combined total for a line. The handheld identifier, time and field validation rules carry across, including optional trace. Do not accept mixed dialects.

**Replay identity.** Store the handheld form without trace or version. Put one row per line in case-sensitive code order. Use the same UTC ISO representation as the existing instant converter, including subseconds when present. The whole normalized body matters. A new timestamp for the same scan is a conflict unless it represents the same instant. For existing journal rows normalize on comparison too. Historical exports may retain offsets and original row order. Never rewrite an applied entry to acknowledge a retry.

Bridge stores events in one sequence per order, shared with the tills. Timestamps are evidence of occurrence, never sequence numbers. A clerk may enter an old paper receipt today. Gaps are handled under the gap desk agreement.
