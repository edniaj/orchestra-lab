from functools import partial

from django.db import transaction

from . import confirmations


def record_edit(order):
    store = order._state.db
    items = order.items.using(store).all()
    order.total_cents = order.shipping_cents + sum(
        item.quantity * item.unit_cents for item in items
    )
    order.save(using=store, update_fields=["total_cents"])
    message = confirmations.Confirmation(store, order.pk, order.total_cents)
    transaction.on_commit(partial(confirmations.enqueue, message), using=store)
