"""Apply physical work under the caller's packet savepoint."""

from django.db.models import Sum

from .models import Movement


class Rejected(Exception):
    pass


def apply(packet):
    source = None
    if packet.op == "return":
        source = packet.order.packets.filter(
            event=packet.body["source"], applied=True, op="ship", seq__lt=packet.seq
        ).first()
        if source is None:
            raise Rejected("source")
    for row in packet.body["lines"]:
        line = packet.order.lines.get(code=row["line"])
        if source is None:
            pick(packet, line, row["qty"])
        else:
            receive(packet, source, line, row["qty"])
        line.save(update_fields=["dispatched", "cancelled", "returned"])


def record(packet, hold, start, units, origin=None):
    hold.bin.save(update_fields=["on_hand", "held", "quarantine"])
    hold.save(update_fields=["dispatched", "cancelled", "returned"])
    Movement.objects.create(
        packet=packet, hold=hold, start=start, units=units, origin=origin
    )


def pick(packet, line, left):
    if left > line.open_units:
        raise Rejected("quantity")
    dispatch = packet.op == "ship"
    rank = "rank" if dispatch else "-rank"
    for hold in line.holds.select_related("bin").order_by(rank):
        take = min(left, hold.remaining)
        if not take:
            continue
        hold.bin.held -= take
        if dispatch:
            first = line.dispatched
            hold.bin.on_hand -= take
            hold.dispatched += take
            line.dispatched += take
        else:
            hold.cancelled += take
            line.cancelled += take
            first = line.ordered - line.cancelled
        record(packet, hold, first, take)
        left -= take
        if not left:
            return
    raise Rejected("quantity")


def receive(packet, source, line, left):
    spans = (
        source.moves.filter(hold__line=line)
        .annotate(credited=Sum("receipts__units", default=0))
        .select_related("hold__bin")
        .order_by("-start")
    )
    for outbound in spans:
        remaining = outbound.units - outbound.credited
        take = min(left, remaining)
        if not take:
            continue
        hold = outbound.hold
        if packet.body["reason"] == "restock":
            hold.bin.on_hand += take
        else:
            hold.bin.quarantine += take
        hold.returned += take
        line.returned += take
        record(packet, hold, outbound.start + remaining - take, take, outbound)
        left -= take
        if not left:
            return
    raise Rejected("quantity")
