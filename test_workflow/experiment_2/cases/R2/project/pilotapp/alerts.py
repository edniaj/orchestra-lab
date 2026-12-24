"""Notifications to the room controller."""
from . import gateway
from .models import Wakeup


def notify(network, room, changed):
    if changed:
        try:
            gateway.publish(gateway.Alert(
                network.slug, room.code, network.revision, (), tuple(changed)
            ))
        except gateway.BrokerOffline:
            Wakeup.objects.create(
                network=network, room_code=room.code, revision=network.revision,
                refresh=changed, drops=[], attempts=1,
            )


def drain(network_id):
    queue = Wakeup.objects.filter(network_id=network_id, delivered=False)
    for item in queue.order_by("revision", "room_code"):
        try:
            gateway.publish(gateway.Alert(
                item.network.slug, item.room_code, item.revision,
                tuple(item.drops), tuple(item.refresh)
            ))
        except gateway.BrokerOffline:
            break
        item.delivered = True
        item.save()
