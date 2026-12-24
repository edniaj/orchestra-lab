"""Page by applied revision and never send mail for the historical import."""

from django.db import transaction
from django.db.models import Prefetch

from . import accounting
from .models import Document, Movement, Order


class Mismatch(Exception):
    """The event key disagrees with an existing entry."""


@transaction.atomic
def restore(shop, ref, *, after=0, limit=100):
    order = Order.objects.select_for_update().get(shop_id=shop, code=ref)
    page = (
        order.packets.filter(applied=True, seq__gt=after)
        .order_by("seq").select_related("document")
        .prefetch_related(Prefetch(
            "moves", queryset=Movement.objects.select_related("hold__line")
        ))[:limit]
    )
    ledger = accounting.Ledger(order, after)
    created = 0
    for packet in page:
        amounts = ledger.post(packet)
        document = getattr(packet, "document", None)
        if document is not None:
            if amounts is None or any(
                getattr(document, key) != amount for key, amount in amounts.items()
            ):
                raise Mismatch(packet.event)
        elif amounts is not None:
            Document.objects.create(packet=packet, archived=True, sent=True, **amounts)
            created += 1
        after = packet.seq
    return {"after": after, "created": created}
