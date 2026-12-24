"""Coverage card projections, including the original expectations at release."""

from decimal import localcontext

from .calendar import parse_cell
from .clock import instant, stamp
from .consensus import summarize
from .metrics import show
from .pricing import currency_for, price
from .tape import Tape


def compare(tape, cell, cutoff):
    filings = sorted(tape.events(cell, "actual", cutoff), key=lambda row: row.sequence)
    first = filings[0] if filings and filings[0].sequence == 1 else None
    lock = max(first.published, first.hold or first.published) if first else None
    book, middle = summarize(tape, cell, lock or cutoff, inclusive=lock is None)
    card = {
        "key": cell.key,
        "as_of": stamp(cutoff),
        "currency": currency_for(cell),
        "status": "incomplete" if filings else "pending",
        "first": first.token if first else None,
        "locked_at": stamp(lock) if lock else None,
        "history": [row.token for row in filings],
        "forecast": book,
        "actual": None,
        "delta": None,
        "surprise_bp": None,
    }
    if not first:
        return card
    current = filings[-1]
    if current.wire["state"] == "withdrawn":
        card["status"] = "withdrawn"
        return card
    reading = price(tape, current, cutoff, day=first.published.date())
    if reading is None:
        card["actual"] = {"id": current.token, "value": None, "fx": None}
        card["status"] = "unpriced"
        return card
    card["actual"] = {"id": current.token, "value": show(reading.value), "fx": reading.fx}
    if middle is None:
        card["status"] = "thin"
        return card
    with localcontext() as ctx:
        ctx.prec = 80
        delta = reading.value - middle
        card["delta"] = show(delta)
        card["status"] = "beat" if delta > 0 else "miss" if delta < 0 else "met"
        if cell.metric == "margin":
            card["surprise_bp"] = show(delta * 100, 0)
        elif middle != 0:
            card["surprise_bp"] = show(delta * 10000 / abs(middle), 0)
    return card


def comparison(key, at):
    cell = parse_cell(key)
    cutoff = instant(at)
    return compare(Tape([cell], cutoff), cell, cutoff)
