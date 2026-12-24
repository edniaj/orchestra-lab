"""Canonicalize handheld and Bridge scans before claiming a revision."""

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
    try:
        return _decode(payload)
    except (KeyError, TypeError) as exc:
        raise Invalid from exc


def _decode(payload):
    if not isinstance(payload, dict):
        raise Invalid
    version = payload.get("v", 1)
    if type(version) is not int or version not in (1, 2):
        raise Invalid
    if version == 1:
        keys = ("id", "seq", "at", "op", "lines")
        label, count = "line", "qty"
        source, quality = "source", "reason"
        reasons = {"restock": "restock", "quarantine": "quarantine"}
        op = payload["op"]
        if op not in ("ship", "cancel", "return"):
            raise Invalid
    else:
        keys = ("message", "revision", "occurred", "kind", "items")
        label, count = "ref", "units"
        source, quality = "shipment", "quality"
        reasons = {"A": "restock", "B": "quarantine"}
        op = {
            "despatched": "ship", "released": "cancel", "received": "return",
        }[payload["kind"]]
    if "trace" in payload and not isinstance(payload["trace"], str):
        raise Invalid
    event, seq, at, _, rows = (payload[key] for key in keys)
    if not isinstance(rows, list) or not rows:
        raise Invalid
    counts = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {label, count}:
            raise Invalid
        line = identifier(row[label])
        if version == 1 and line in counts:
            raise Invalid
        counts[line] = positive(counts.get(line, 0) + positive(row[count]))
    result = {
        "id": identifier(event), "seq": positive(seq), "op": op,
        "at": instant(at),
        "lines": [{"line": key, "qty": counts[key]} for key in sorted(counts)],
    }
    allowed = {*keys, "trace", "v"}
    if op == "return":
        allowed.update((source, quality))
        result["source"] = identifier(payload[source])
        result["reason"] = reasons[payload[quality]]
    if payload.keys() - allowed:
        raise Invalid
    return result
