"""First tablet integration. The park-and-resume build uses the same route."""
from . import gateway, wire
from .models import Change


def page(network, room, lower, upper, query):
    after = int(query.get("after", 0))
    limit = int(query.get("limit", 20))
    changes = Change.objects.filter(network=network, revision__gt=after)
    events = []
    for record in changes.order_by("revision", "position")[:limit]:
        card = record.after or record.before
        if card["room"] != room or not lower <= wire.instant(card["start"]) < upper:
            continue
        events.append({
            "revision": record.revision,
            "key": card["key"],
            "row": record.after,
        })
    return {"events": events, "next": None, "watermark": network.revision}
