"""Checkout admission and reservation under the shop's serial writer."""

from dataclasses import dataclass

from django.db import transaction

from .models import Bin, Hold, Line, Order


class NoStock(Exception):
    pass


@dataclass(frozen=True)
class BasketLine:
    code: str
    sku: str
    units: int
    gross: int
    tax: int


@transaction.atomic
def reserve(shop, code, basket, *, freight=0, currency="EUR", program="retail"):
    order = Order.objects.create(
        shop_id=shop, code=code, program=program, currency=currency, freight=freight
    )
    for entry in basket:
        if entry.units <= 0 or not 0 <= entry.tax <= entry.gross:
            raise ValueError(entry)
        line = Line.objects.create(
            order=order, code=entry.code, sku=entry.sku,
            ordered=entry.units, gross=entry.gross, tax=entry.tax,
        )
        bins = (
            Bin.objects.select_for_update()
            .filter(shop_id=shop, sku=entry.sku)
            .order_by("priority", "depot")
        )
        left = entry.units
        for rank, stock in enumerate(bins):
            take = min(left, stock.free)
            if take:
                Hold.objects.create(line=line, rank=rank, bin=stock, units=take)
                stock.held += take
                stock.save(update_fields=["held"])
                left -= take
            if not left:
                break
        if left:
            raise NoStock(entry.sku)
    return order
