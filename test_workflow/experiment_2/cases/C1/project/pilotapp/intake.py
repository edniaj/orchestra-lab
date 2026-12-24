"""Service shared by HTTP and the unattended forwarder."""

from django.db import transaction

from . import billing, inventory, wire
from .models import Order, Packet


@transaction.atomic
def receive(shop, ref, payload):
    try:
        order = Order.objects.select_for_update().get(shop_id=shop, code=ref)
    except Order.DoesNotExist:
        return 404, {"error": "unknown"}
    try:
        body = wire.decode(payload)
    except wire.Invalid:
        return 400, {"error": "invalid"}
    if order.packets.filter(event=body["id"]).exists():
        return 200, {"status": "duplicate", "cursor": order.cursor, "dropped": []}
    if body["seq"] != order.cursor + 1:
        return 409, {"error": "sequence"}
    packet = Packet.objects.create(
        order=order, seq=body["seq"], event=body["id"], op=body["op"],
        at=body["at"], body=body,
    )
    try:
        inventory.apply(packet)
    except inventory.Rejected as exc:
        return 409, {"error": str(exc)}
    billing.issue(packet)
    packet.applied = True
    packet.save(update_fields=["applied"])
    order.cursor = packet.seq
    order.save(update_fields=["cursor"])
    return 201, {"status": "applied", "cursor": order.cursor, "dropped": []}
