"""Resolve imported slots before applying room or instant filters."""
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Prefetch

from . import wire
from .models import Pattern, Pin, Series


def schedule(network):
    return Series.objects.filter(network=network).select_related("room").prefetch_related(
        Prefetch("patterns", queryset=Pattern.objects.select_related("room")),
        Prefetch("pins", queryset=Pin.objects.select_related("room")),
    )


def dates(series):
    index = 0
    day = series.first
    while index < series.count:
        if day.isoweekday() in series.weekdays:
            index += 1
            yield index, day
        day += timedelta(days=1)
        if day.isoweekday() == 1:
            day += timedelta(weeks=series.stride - 1)


def opening(day, booking, zone):
    local = datetime.combine(day, booking.wall)
    destination = booking.room
    clock = ZoneInfo(zone or destination.zone)
    early = local.replace(fold=0, tzinfo=clock).astimezone(UTC)
    late = local.replace(fold=1, tzinfo=clock).astimezone(UTC)
    if early >= late:
        # In a gap the pre-transition offset carries us forward by its width.
        return early
    if not zone and destination.first_bell:
        return early
    return late


def project(series):
    pins = {pin.slot: pin for pin in series.pins.all()}
    patterns = {pattern.slot: pattern for pattern in series.patterns.all()}
    active = series
    for slot, day in dates(series):
        active = patterns.get(slot, active)
        pin = pins.get(slot)
        if pin and pin.day is None:
            continue
        booking = pin or active
        start = opening(pin.day if pin else day, booking, series.zone)
        yield slot, {
            "key": f"{series.code}~{slot}",
            "origin": day.isoformat(),
            "room": booking.room.code,
            "start": wire.stamp(start),
            "end": wire.stamp(start + timedelta(minutes=booking.minutes)),
        }


def visible(row, room, lower, upper):
    return (
        row is not None
        and (room is None or row["room"] == room)
        and wire.instant(row["start"]) < upper
        and wire.instant(row["end"]) > lower
    )


def window(network, lower, upper, room=None):
    rows = (
        row for item in schedule(network)
        for _, row in project(item)
        if visible(row, room, lower, upper)
    )
    return sorted(rows, key=wire.ordering)


def occupied(network, target, proposed):
    """Sweep the room calendars, ignoring conflicts between untouched series."""
    reset = {
        code: timedelta(minutes=delay)
        for code, delay in network.room_set.values_list("code", "reset_minutes")
    }
    spans = [(row, True) for row in proposed.values()]
    for other in schedule(network).exclude(pk=target.pk):
        spans.extend((row, False) for _, row in project(other))
    ends = {}
    for row, ours in sorted(spans, key=lambda pair: wire.ordering(pair[0])):
        room = row["room"]
        start = wire.instant(row["start"])
        free = wire.instant(row["end"]) + reset[room]
        if ends.get((room, True), start) > start:
            return True
        if ours and ends.get((room, False), start) > start:
            return True
        ends[room, ours] = max(free, ends.get((room, ours), free))
    return False
