"""Atomic desk commands, serialised by network."""
import json
import re
from datetime import date, time

from django.db import transaction
from django.shortcuts import get_object_or_404

from . import alerts, planner
from .models import Change, Network, Pattern, Pin, Receipt, Room, Series


class Refused(Exception):
    def __init__(self, code, status=400):
        self.code = code
        self.status = status
        super().__init__(code)


def require(condition):
    if not condition:
        raise Refused("command")


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value)


def number(value, lower, upper):
    return type(value) is int and lower <= value <= upper


def validate(series, op, rooms):
    require(isinstance(op, dict) and number(op.get("slot"), 1, series.count))
    action = op.get("op")
    required = {"op", "slot"}
    if action in ("cancel", "restore"):
        require(set(op) == required)
        return {}
    require(action in ("move", "from"))
    required.update(("room", "wall", "minutes"))
    if action == "move":
        required.add("day")
    elif "through" in op:
        required.add("through")
        require(number(op["through"], op["slot"], series.count))
    require(set(op) == required and number(op["minutes"], 1, 1440))
    require(isinstance(op["room"], str) and op["room"] in rooms)
    require(isinstance(op["wall"], str) and re.fullmatch(r"[0-9]{2}:[0-9]{2}", op["wall"]))
    try:
        fields = {
            "wall": time.fromisoformat(op["wall"]),
            "room": rooms[op["room"]],
            "minutes": op["minutes"],
        }
        if action == "move":
            require(isinstance(op["day"], str))
            day = date.fromisoformat(op["day"])
            require(day.isoformat() == op["day"] and 2000 <= day.year <= 2099)
            fields["day"] = day
        return fields
    except ValueError as exc:
        raise Refused("command") from exc


def install(series, slot, stop, fields):
    patterns = Pattern.objects.filter(series=series)
    if stop is None:
        patterns.update_or_create(series=series, slot=slot, defaults=fields)
        return

    if stop < series.count:
        resume = patterns.filter(slot__lte=stop + 1).order_by("-slot").first() or series
        patterns.get_or_create(series=series, slot=stop + 1, defaults={
            "wall": resume.wall, "room": resume.room, "minutes": resume.minutes,
        })
    patterns.filter(slot__range=(slot, stop)).delete()
    patterns.create(series=series, slot=slot, **fields)


def apply(series, op, fields):
    slot = op["slot"]
    where = {"series": series, "slot": slot}
    if op["op"] == "restore":
        Pin.objects.filter(**where).delete()
    elif op["op"] == "cancel":
        Pin.objects.update_or_create(
            **where, defaults={"day": None, "room": None, "wall": None, "minutes": None}
        )
    elif op["op"] == "move":
        Pin.objects.update_or_create(**where, defaults=fields)
    else:
        install(series, slot, op.get("through"), fields)


def journal(network, before, after):
    records = []
    for slot in sorted(before.keys() | after.keys()):
        if before.get(slot) != after.get(slot):
            records.append(Change.objects.create(
                network=network, revision=network.revision, position=len(records) + 1,
                before=before.get(slot), after=after.get(slot),
            ))
    return records


@transaction.atomic
def submit(network, device, code, body):
    network = Network.objects.select_for_update().get(pk=network.pk)
    series = get_object_or_404(Series, network=network, code=code)
    require(isinstance(body, dict) and identifier(body.get("ticket")))
    identity = {"network": network, "device": device, "ticket": body["ticket"]}
    command = {"series": code, "body": body}
    receipt = Receipt.objects.filter(**identity).first()
    if receipt:
        if json.dumps(receipt.command, sort_keys=True) != json.dumps(command, sort_keys=True):
            raise Refused("ticket", 409)
        return receipt.reply

    require(set(body) == {"version", "changes", "ticket"})
    require(type(body["version"]) is int and body["version"] >= 1)
    operations = body["changes"]
    require(isinstance(operations, list) and 1 <= len(operations) <= 64)
    if body["version"] != series.version:
        raise Refused("stale", 409)
    rooms = {room.code: room for room in Room.objects.filter(network=network)}
    parsed = [validate(series, op, rooms) for op in operations]
    before = dict(planner.project(series))
    for op, fields in zip(operations, parsed):
        apply(series, op, fields)
    after = dict(planner.project(series))
    if planner.occupied(network, series, after):
        raise Refused("occupied", 409)

    series.version += 1
    series.save(update_fields=["version"])
    network.revision += 1
    network.save(update_fields=["revision"])
    records = journal(network, before, after)
    alerts.enqueue(network, records)
    reply = {
        "version": series.version,
        "revision": network.revision,
        "changed": [(record.before or record.after)["key"] for record in records],
    }
    Receipt.objects.create(**identity, command=command, reply=reply)
    return reply
