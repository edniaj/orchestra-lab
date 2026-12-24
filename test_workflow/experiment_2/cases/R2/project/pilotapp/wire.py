"""Room display protocol shared by the scheduler, board and archive."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo


def instant(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("offset")
    return parsed.astimezone(UTC)


def stamp(value):
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def interval(query):
    lower, upper = instant(query["start"]), instant(query["end"])
    if lower >= upper:
        raise ValueError("empty")
    return lower, upper


def localized(row, room):
    zone = ZoneInfo(room.zone)
    return {
        "key": row["key"],
        "opens": instant(row["start"]).astimezone(zone).isoformat(),
        "closes": instant(row["end"]).astimezone(zone).isoformat(),
    }


def ordering(row):
    return row["start"], row["room"], row["key"]
