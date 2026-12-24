"""Read the sealed physical journals shipped by the retired depot application.

The old team exported bins and holds as closing balances, plus each historical
move with its original span. Loading a journal never triggers the live API.
"""

from django.db import transaction

from .models import Bin, Hold, Line, Movement, Order, Packet, Shop


@transaction.atomic
def install(journal):
    shop = Shop.objects.get_or_create(
        code=journal["shop"], defaults={"zone": journal["zone"]}
    )[0]
    order = Order.objects.create(shop=shop, **journal["header"])
    bins = {
        key: Bin.objects.create(shop=shop, **values)
        for key, values in journal["bins"].items()
    }
    holds = {}
    for sku in journal["basket"]:
        line = Line.objects.create(order=order, **sku["line"])
        for key, item in sku["holds"].items():
            values = dict(item)
            stock = bins[values.pop("bin")]
            holds[key] = Hold.objects.create(bin=stock, line=line, **values)
    spans = {}
    for body, moves in journal["history"]:
        packet = Packet.objects.create(
            order=order, event=body["id"], at=body["at"], seq=body["seq"],
            op=body["op"], body=body, applied=True,
        )
        for key, start, units in moves:
            previous = spans.get((body.get("source"), key))
            spans[packet.event, key] = Movement.objects.create(
                packet=packet, hold=holds[key], start=start, units=units, origin=previous
            )
    return order
