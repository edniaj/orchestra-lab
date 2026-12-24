"""Remaining stock projection used by the original ship-all screen."""

from .models import Bin, Line, Movement


class Rejected(Exception):
    pass


def apply(packet):
    for row in packet.body["lines"]:
        try:
            line = packet.order.lines.get(code=row["line"])
        except Line.DoesNotExist:
            raise Rejected("line")
        quantity = row["qty"]
        if quantity > line.open_units:
            raise Rejected("quantity")
        hold = line.holds.filter(units__gte=quantity).order_by("rank").first()
        if hold is None or hold.remaining < quantity:
            raise Rejected("quantity")
        stock = Bin.objects.get(pk=hold.bin_id)
        stock.held -= quantity
        if packet.op == "ship":
            stock.on_hand -= quantity
            first = line.dispatched
            hold.dispatched += quantity
            line.dispatched += quantity
        else:
            first = line.ordered - line.cancelled - quantity
            hold.cancelled += quantity
            line.cancelled += quantity
        stock.save()
        hold.save()
        line.save()
        Movement.objects.create(packet=packet, hold=hold, start=first, units=quantity)
