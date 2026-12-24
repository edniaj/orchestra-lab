from functools import partial

from django.db import transaction

from . import confirmations
from .models import Order


def reprice(order):
    subtotal = sum(item.quantity * item.unit_cents for item in order.items.all())
    order.total_cents = order.shipping_cents + subtotal
    order.save()


def record_edit(order):
    reprice(order)
    transaction.on_commit(partial(_send_confirmation, order._state.db, order.pk))


def _send_confirmation(store, order_id):
    order = Order.objects.using(store).get(pk=order_id)
    confirmations.enqueue(confirmations.Confirmation(store, order_id, order.total_cents))
