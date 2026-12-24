"""Price one event at its own revision, for both the live till and restoration."""

from django.db.models import Sum

from .models import Movement


def share(amount, count, first, units):
    return amount * (first + units) // count - amount * first // count


class Ledger:
    def __init__(self, order, after):
        self.order = order
        self.ordered = order.lines.aggregate(n=Sum("ordered", default=0))["n"]
        prior = (
            Movement.objects.filter(
                packet__order=order, packet__applied=True, packet__seq__lte=after
            )
            .values("packet__op").annotate(n=Sum("units"))
        )
        self.count = {"ship": 0, "return": 0, "cancel": 0}
        for row in prior:
            self.count[row["packet__op"]] = row["n"]

    def closed_claim(self):
        sent = self.count["ship"]
        return (
            self.order.program == "harbour"
            and sent > 0 and sent == self.count["return"]
            and sent + self.count["cancel"] == self.ordered
        )

    def post(self, packet):
        freight = self.order.freight if packet.op == "ship" and not self.count["ship"] else 0
        before = self.closed_claim()
        goods = tax = 0
        for span in packet.moves.all():
            self.count[packet.op] += span.units
            if packet.op == "cancel":
                continue
            line = span.hold.line
            sign = 1 if packet.op == "ship" else -1
            goods += sign * share(line.gross, line.ordered, span.start, span.units)
            tax += sign * share(line.tax, line.ordered, span.start, span.units)
        if not before and self.closed_claim():
            freight -= self.order.freight
        if packet.op == "cancel" and not freight:
            return None
        return {"goods": goods, "tax": tax, "freight": freight}


def amounts(packet):
    return Ledger(packet.order, packet.seq - 1).post(packet)
