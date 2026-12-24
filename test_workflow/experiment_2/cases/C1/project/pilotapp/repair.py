"""Invoice index rebuild. Used on small retail conversions since the spring."""

from django.db import transaction

from . import billing
from .models import Document, Order


class Mismatch(Exception):
    """The event key disagrees with an existing entry."""


@transaction.atomic
def restore(shop, ref, *, after=0, limit=100):
    order = Order.objects.get(shop_id=shop, code=ref)
    page = order.packets.filter(seq__gt=after).order_by("seq")[:limit]
    created = 0
    for packet in page:
        if not Document.objects.filter(packet=packet).exists():
            billing.issue(packet)
            created += 1
        after = packet.seq
    return {"after": after, "created": created}
