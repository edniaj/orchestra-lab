"""Legacy coverage cards. Reports and watch lists share this layout."""

from decimal import Decimal

from .calendar import parse_cell
from .clock import instant, stamp
from .consensus import summarize
from .metrics import show
from .pricing import currency_for, price
from .tape import Tape


def compare(tape, cell, cutoff):
    filings = tape.events(cell, "actual", cutoff)
    book = summarize(tape, cell, cutoff)
    card = {
        "key": cell.key,
        "as_of": stamp(cutoff),
        "currency": currency_for(cell),
        "status": "pending",
        "first": None,
        "locked_at": None,
        "history": [row.token for row in filings],
        "forecast": book,
        "actual": None,
        "delta": None,
        "surprise_bp": None,
    }
    if not filings:
        return card
    current = filings[-1]
    card["first"] = current.token
    card["locked_at"] = stamp(current.published)
    if current.wire["state"] == "withdrawn":
        card["status"] = "withdrawn"
        return card
    value, fx = price(tape, current, cutoff)
    card["actual"] = {"id": current.token, "value": show(value), "fx": fx}
    expected = book["median"]
    if expected is None:
        card["status"] = "thin"
        return card
    base = Decimal(expected)
    delta = value - base
    card["delta"] = show(delta)
    card["status"] = "beat" if delta > 0 else "miss" if delta < 0 else "met"
    if base:
        card["surprise_bp"] = show(delta / base * 10000, 0)
    return card


def comparison(key, at):
    cell = parse_cell(key)
    cutoff = instant(at)
    return compare(Tape([cell], cutoff), cell, cutoff)
