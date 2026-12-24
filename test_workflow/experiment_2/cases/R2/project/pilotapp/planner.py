"""Build operator calendar cards for a network."""
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from . import wire
from .models import Series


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


def project(series):
    pins = {pin.slot: pin for pin in series.pins.all()}
    active = series
    for slot, day in dates(series):
        pattern = series.patterns.filter(slot=slot).first()
        if pattern:
            active = pattern
        pin = pins.get(slot)
        if pin and pin.day is None:
            continue
        booking = pin or active
        zone = ZoneInfo(series.zone or series.room.zone)
        opening = datetime.combine(pin.day if pin else day, booking.wall, zone)
        closing = opening + timedelta(minutes=booking.minutes)
        yield slot, {
            "key": f"{series.code}~{slot}",
            "origin": day.isoformat(),
            "room": booking.room.code,
            "start": wire.stamp(opening),
            "end": wire.stamp(closing),
        }


def window(network, lower, upper, room=None):
    series = Series.objects.filter(network=network)
    if room:
        series = series.filter(room__code=room)
    result = []
    for item in series:
        for _, row in project(item):
            if lower <= wire.instant(row["start"]) < upper:
                result.append(row)
    return sorted(result, key=wire.ordering)
