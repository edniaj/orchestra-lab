"""Replay frozen before/after images in a bounded revision range."""
from django.db.models import Q

from . import gateway, planner, wire
from .models import Change


def unsigned(value):
    if not value.isascii() or not value.isdecimal():
        raise ValueError("number")
    return int(value)


def page(network, room, lower, upper, query):
    scope = [network.slug, room, wire.stamp(lower), wire.stamp(upper)]
    limit = unsigned(query.get("limit", "20"))
    if not 1 <= limit <= 100 or ("after" in query) == ("next" in query):
        raise ValueError("cursor")

    if "next" in query:
        after, high, last = gateway.decode(query["next"], scope)
    else:
        after = unsigned(query["after"])
        high = network.revision
        last = [after, 0]
    if after > high:
        raise ValueError("cursor")

    changes = Change.objects.filter(
        network=network, revision__gt=after, revision__lte=high,
    ).filter(
        Q(revision__gt=last[0]) | Q(revision=last[0], position__gt=last[1])
    ).order_by("revision", "position")
    events = []
    token = None
    for record in changes.iterator(chunk_size=100):
        before = planner.visible(record.before, room, lower, upper)
        after_visible = planner.visible(record.after, room, lower, upper)
        if not before and not after_visible:
            continue
        if len(events) == limit:
            token = gateway.encode(scope, after, high, last)
            break
        events.append({
            "revision": record.revision,
            "key": (record.after or record.before)["key"],
            "row": record.after if after_visible else None,
        })
        last = [record.revision, record.position]
    return {"events": events, "next": token, "watermark": after if token else high}
