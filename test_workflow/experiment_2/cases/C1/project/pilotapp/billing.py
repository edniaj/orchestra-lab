"""Persist a till document and pass it on to the billing desk."""

from . import accounting, courier
from .models import Document


def deliver(document):
    packet = document.packet
    order = packet.order
    courier.publish(courier.Advice(
        order.shop_id, order.code, packet.event, order.currency,
        document.goods, document.tax, document.freight,
    ))
    document.sent = True
    document.save(update_fields=["sent"])


def issue(packet):
    amounts = accounting.amounts(packet)
    if amounts is not None:
        deliver(Document.objects.create(packet=packet, **amounts))


def retry(shop, limit=100):
    pending = Document.objects.filter(
        packet__order__shop_id=shop, sent=False
    ).order_by("pk")
    count = 0
    for document in pending[:limit]:
        deliver(document)
        count += 1
    return count
