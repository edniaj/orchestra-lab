"""V6 desk upload format. Used for offline spooling and rejected form highlights."""
import re
from datetime import date, time


def number(value, minimum, maximum=None):
    return (
        type(value) is int
        and minimum <= value
        and (maximum is None or value <= maximum)
    )


def slot_issues(index, item, catalogue, count, guests=False):
    prefix = f"changes[{index}]"
    if not isinstance(item, dict):
        yield prefix
        return
    fields = {"op", "slot"}
    if not number(item.get("slot"), 1, count):
        yield prefix + ".slot"
    kind = item.get("op")
    if kind in ("move", "from"):
        fields.update(("room", "minutes", "wall"))
        if item.get("room") not in catalogue:
            yield prefix + ".room"
        if not number(item.get("minutes"), 1, 1440):
            yield prefix + ".minutes"
        try:
            if not re.fullmatch(r"[0-9]{2}:[0-9]{2}", item.get("wall")):
                raise ValueError
            time.fromisoformat(item["wall"])
        except (TypeError, ValueError):
            yield prefix + ".wall"
        if kind == "move":
            fields.add("day")
            try:
                day = date.fromisoformat(item.get("day"))
                if day.isoformat() != item["day"] or not 2000 <= day.year <= 2099:
                    yield prefix + ".day"
            except (TypeError, ValueError):
                yield prefix + ".day"
        if guests and kind == "from" and "through" in item:
            fields.add("through")
            if not number(item["through"], 1, count):
                yield prefix + ".through"
            elif number(item.get("slot"), 1, count) and item["through"] < item["slot"]:
                yield prefix + ".through"
    elif kind not in ("cancel", "restore"):
        yield prefix + ".op"
    if set(item) != fields:
        yield prefix + ".fields"


def highlights(packet, *, count, catalogue, guests=False):
    if not isinstance(packet, dict) or set(packet) != {"ticket", "version", "changes"}:
        yield "packet"
        return
    if not number(packet["version"], 1):
        yield "version"
    ticket = packet["ticket"]
    if not isinstance(ticket, str) or not re.fullmatch("[a-zA-Z0-9_-]{1,64}", ticket):
        yield "ticket"
    batch = packet["changes"]
    if not isinstance(batch, list) or not 1 <= len(batch) <= 64:
        yield "changes"
        return
    for index, item in enumerate(batch):
        yield from slot_issues(index, item, catalogue, count, guests)
