"""Claim and apply a scan with any waiting suffix in one shop transaction."""

from django.db import transaction
from django.db.models import Q

from . import billing, inventory, wire
from .models import Order, Packet


def receipt(order, code, status, dropped=()):
    return code, {"status": status, "cursor": order.cursor, "dropped": list(dropped)}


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

    matches = list(order.packets.filter(Q(event=body["id"]) | Q(seq=body["seq"])))
    for existing in matches:
        if existing.event == body["id"]:
            if wire.decode(existing.body) != body:
                return 409, {"error": "conflict"}
            return receipt(order, 200, "duplicate")
    if matches or body["seq"] <= order.cursor:
        return 409, {"error": "sequence"}
    codes = [row["line"] for row in body["lines"]]
    if order.lines.filter(code__in=codes).count() != len(codes):
        return 409, {"error": "line"}

    packet = Packet.objects.create(
        order=order, seq=body["seq"], event=body["id"], op=body["op"],
        at=body["at"], body=body,
    )
    if packet.seq != order.cursor + 1:
        return receipt(order, 202, "waiting")
    dropped = []
    current = packet
    while current is not None:
        try:
            # Isolate a business rejection from the successfully released prefix.
            with transaction.atomic():
                inventory.apply(current)
                billing.issue(current)
                current.applied = True
                current.save(update_fields=["applied"])
        except inventory.Rejected as exc:
            current.delete()
            if current is packet:
                return 409, {"error": str(exc)}
            dropped.append(current.event)
            break
        order.cursor = current.seq
        current = order.packets.filter(seq=order.cursor + 1, applied=False).first()
    order.save(update_fields=["cursor"])
    return receipt(order, 201, "applied", dropped)
