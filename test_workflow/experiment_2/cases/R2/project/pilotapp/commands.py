"""Operator edits to imported class schedules."""
from datetime import date, time

from django.shortcuts import get_object_or_404

from . import alerts, planner
from .models import Change, Pattern, Pin, Room, Series


class Refused(Exception):
    def __init__(self, code, status=400):
        self.code = code
        self.status = status
        super().__init__(code)


def apply(series, op):
    where = {"series": series, "slot": op["slot"]}
    if op["op"] == "cancel":
        Pin.objects.update_or_create(**where, defaults={"day": None})
        return
    if op["op"] == "restore":
        Pin.objects.filter(**where).delete()
        return
    room = get_object_or_404(Room, network=series.network, code=op["room"])
    fields = {"room": room, "wall": time.fromisoformat(op["wall"]), "minutes": op["minutes"]}
    if op["op"] == "from":
        Pattern.objects.filter(series=series, slot__gte=op["slot"]).delete()
        Pin.objects.filter(series=series, slot__gte=op["slot"]).delete()
        Pattern.objects.create(**where, **fields)
    elif op["op"] == "move":
        fields["day"] = date.fromisoformat(op["day"])
        Pin.objects.update_or_create(**where, defaults=fields)
    else:
        raise Refused("command")


def submit(network, device, code, body):
    series = get_object_or_404(Series, network=network, code=code)
    if body.get("version") != series.version:
        raise Refused("stale", 409)
    before = dict(planner.project(series))
    try:
        for op in body["changes"]:
            apply(series, op)
    except (ValueError, KeyError, TypeError) as exc:
        raise Refused("command") from exc

    series.version += 1
    series.save(update_fields=["version"])
    network.revision += 1
    network.save(update_fields=["revision"])
    after = dict(planner.project(series))
    changed = []
    for position, slot in enumerate(sorted(before.keys() | after.keys()), 1):
        if before.get(slot) == after.get(slot):
            continue
        Change.objects.create(
            network=network, revision=network.revision, position=position,
            before=before.get(slot), after=after.get(slot),
        )
        changed.append(f"{code}~{slot}")
    alerts.notify(network, series.room, changed)
    return {"version": series.version, "revision": network.revision, "changed": changed}
