"""Partner envelope decoder shared with the overnight archive importer."""

import re
from decimal import Decimal

from .calendar import REPORTING, resolve
from .clock import day, instant
from .metrics import MEASURES
from .models import Packet
from .registry import DESKS

COMMON = {"id", "kind", "source", "seq", "published", "received"}
STUDY = {"ticker", "period", "metric", "state"}
READING = {"amount", "unit", "currency"}
FIX = {"base", "quote", "day", "factor"}
DECIMAL = re.compile(r"-?[0-9]{1,12}(?:\.[0-9]{1,8})?")
TOKEN = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}")
CURRENCIES = frozenset(REPORTING.values())


def _envelope(raw):
    if not isinstance(raw, dict) or not COMMON <= raw.keys():
        raise ValueError("Missing envelope")
    if not isinstance(raw["id"], str) or not TOKEN.fullmatch(raw["id"]):
        raise ValueError("Bad partner ID")
    if type(raw["seq"]) is not int or not 1 <= raw["seq"] <= 2147483647:
        raise ValueError("Bad sequence")
    if raw["kind"] not in ("estimate", "actual", "fix"):
        raise ValueError("Unknown event type")
    if not isinstance(raw["source"], str):
        raise ValueError("Expected source code")
    return Packet(
        token=raw["id"], kind=raw["kind"], source=raw["source"],
        published=instant(raw["published"]), received=instant(raw["received"]),
        hold=instant(raw["hold"]) if "hold" in raw else None,
        sequence=raw["seq"], wire=raw,
    )


def _shape(raw, required):
    if set(raw) - {"hold"} != COMMON | required:
        raise ValueError("Unexpected packet fields")
    if not all(isinstance(raw[key], str) for key in required):
        raise ValueError("Expected text fields")


def _rate(packet):
    raw = packet.wire
    _shape(raw, FIX)
    if packet.source != "close":
        raise ValueError("Unknown rate contributor")
    if raw["base"] not in CURRENCIES or raw["quote"] not in CURRENCIES:
        raise ValueError("Unknown currency")
    if raw["base"] == raw["quote"]:
        raise ValueError("Cross required")
    if not DECIMAL.fullmatch(raw["factor"]) or Decimal(raw["factor"]) <= 0:
        raise ValueError("Expected positive conversion factor")
    packet.instrument = raw["base"] + raw["quote"]
    packet.bucket = day(raw["day"]).isoformat()
    packet.measure = "fx"


def _study(packet):
    raw = packet.wire
    state = raw.get("state")
    if state not in ("live", "withdrawn"):
        raise ValueError("Bad state")
    _shape(raw, STUDY if state == "withdrawn" else STUDY | READING)
    if packet.kind == "actual" and packet.source != "issuer":
        raise ValueError("Actual must come from issuer")
    if packet.kind == "estimate" and packet.source not in DESKS:
        raise ValueError("Unknown contributor")
    packet.instrument = raw["ticker"]
    packet.bucket = resolve(packet.instrument, raw["period"])
    packet.measure = raw["metric"]
    if packet.measure not in MEASURES:
        raise ValueError("Unsupported measure")
    if state == "live":
        if not DECIMAL.fullmatch(raw["amount"]):
            raise ValueError("Expected a fixed-point decimal")
        spec = MEASURES[packet.measure]
        valid = CURRENCIES if spec.monetary else {"-"}
        if raw["currency"] not in valid:
            raise ValueError("Invalid currency for measure")
        if raw["unit"] not in spec.factors:
            raise ValueError("Unsupported denomination")


def decode(raw):
    packet = _envelope(raw)
    if packet.kind == "fix":
        _rate(packet)
    else:
        _study(packet)
    return packet
