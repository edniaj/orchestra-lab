"""Room controller outbox. A single dispatcher drains a network at a time."""
from collections import defaultdict
from functools import partial

from django.db import transaction

from . import gateway
from .models import Wakeup


def enqueue(network, records):
    buckets = defaultdict(lambda: {"drops": [], "refresh": []})
    for record in records:
        old, new = record.before, record.after
        if old and (not new or new["room"] != old["room"]):
            buckets[old["room"]]["drops"].append(old["key"])
        if new:
            buckets[new["room"]]["refresh"].append(new["key"])
    for room, payload in sorted(buckets.items()):
        Wakeup.objects.create(
            network=network, revision=network.revision, room_code=room, **payload
        )
    if buckets:
        transaction.on_commit(partial(drain, network.pk))


def drain(network_id):
    pending = Wakeup.objects.filter(network_id=network_id, delivered=False)
    blocked = set()
    for row in pending.select_related("network").order_by("revision", "room_code"):
        if row.room_code in blocked:
            continue
        row.attempts += 1
        try:
            gateway.publish(gateway.Alert(
                row.network.slug, row.room_code, row.revision,
                tuple(row.drops), tuple(row.refresh)
            ))
        except gateway.BrokerOffline:
            blocked.add(row.room_code)
        else:
            row.delivered = True
        row.save(update_fields=["attempts", "delivered"])
