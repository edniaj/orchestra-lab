"""Clock values at the partner and web boundaries."""

import re
from datetime import UTC, date, datetime

INSTANT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                     r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")


def instant(raw):
    if not isinstance(raw, str) or INSTANT.fullmatch(raw) is None:
        raise ValueError("Expected a timestamp with an offset")
    try:
        return datetime.fromisoformat(raw).astimezone(UTC)
    except OverflowError as exc:
        raise ValueError("Timestamp outside supported UTC range") from exc


def stamp(value):
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def day(raw):
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
        raise ValueError("Expected YYYY-MM-DD")
    return date.fromisoformat(raw)
