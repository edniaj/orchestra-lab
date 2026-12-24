# RC-4 · Goods-in desk

The carton bears a shipment sticker. A receipt relates to exactly one earlier **applied dispatch on the same order**. A line may have travelled in several boxes. Match to that dispatch only. An absent, cross-order, pending or non-dispatch source is a source reject. If the line exists on the order but the named box never carried it, its remaining allowance in that box is zero.

Depots peel units off the back of each named line in that shipment. Work from high original ordinal to low. Take account of earlier receipts for the same dispatch even if a different depot logged them and even when they went to inspection. Each new span points to the exact outbound Movement in origin. The high ordinal on a partially returned span moves down. Leave the original span alone.

A resellable unit goes back to on_hand in its original bin. Inspection adds to quarantine only, which is physically separate from on_hand. Both increase returned totals on the original hold and line. Neither changes held, cancelled or dispatched. Never credit more than the remaining units on any line of the dispatch. Quantity checks apply to the whole receipt. All outbound, release and receipt quantities are positive integers.

The returns cage has no independent parcel numbering. Receipts share the order's scanner sequence, replay and recovery rules.
