"""The persisted Document doubles as the durable invoice spool."""

from functools import partial

from django.db import transaction

from . import accounting, courier
from .models import Document


def deliver(document):
    if document.sent or document.archived:
        return False
    packet = document.packet
    order = packet.order
    advice = courier.Advice(
        order.shop_id, order.code, packet.event, order.currency,
        document.goods, document.tax, document.freight,
    )
    try:
        courier.publish(advice)
    except courier.Unavailable:
        return False
    document.sent = True
    document.save(update_fields=["sent"])
    return True


def pending():
    return Document.objects.filter(
        packet__applied=True, sent=False, archived=False
    ).select_related("packet__order")


def send_if_pending(key):
    document = pending().filter(pk=key).first()
    if document is not None:
        deliver(document)


def issue(packet):
    amounts = accounting.amounts(packet)
    if amounts is not None:
        document = Document.objects.create(packet=packet, **amounts)
        transaction.on_commit(partial(send_if_pending, document.pk))


def retry(shop, limit=100):
    rows = pending().filter(packet__order__shop_id=shop).order_by("pk")[:limit]
    return sum(deliver(document) for document in rows)
