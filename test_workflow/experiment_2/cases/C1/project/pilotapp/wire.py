"""Wire adapter for the first-generation handheld client."""

import re
from datetime import UTC, datetime


class Invalid(Exception):
    pass


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,50}", value):
        raise Invalid
    return value


def positive(value):
    if type(value) is not int or not 1 <= value <= 1_000_000:
        raise Invalid
    return value


def instant(value):
    if not isinstance(value, str):
        raise Invalid
    try:
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:
            raise Invalid
        return dt.astimezone(UTC).isoformat()
    except (ValueError, OverflowError) as exc:
        raise Invalid from exc


def decode(payload):
    if not isinstance(payload, dict) or payload.get("op") not in ("ship", "cancel"):
        raise Invalid
    try:
        rows = payload["lines"]
        if not isinstance(rows, list) or not rows:
            raise Invalid
        lines = [
            {"line": identifier(row["line"]), "qty": positive(row["qty"])}
            for row in rows
        ]
        return {
            "id": identifier(payload["id"]),
            "seq": positive(payload["seq"]),
            "op": payload["op"],
            "at": instant(payload["at"]),
            "lines": lines,
        }
    except (KeyError, TypeError) as exc:
        raise Invalid from exc
