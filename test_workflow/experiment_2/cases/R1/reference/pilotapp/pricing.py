"""Map a source reading into the units on a coverage card."""

from decimal import Decimal, localcontext
from typing import NamedTuple

from .calendar import REPORTING
from .metrics import MEASURES


class Reading(NamedTuple):
    value: Decimal
    fx: str | None


def currency_for(cell):
    return REPORTING[cell.ticker] if MEASURES[cell.metric].monetary else "-"


def price(tape, row, at, *, inclusive=True, day=None):
    raw = row.wire
    spec = MEASURES[row.measure]
    with localcontext() as ctx:
        ctx.prec = 80
        result = Decimal(raw["amount"]) * spec.factors[raw["unit"]]
        if not spec.monetary or raw["currency"] == REPORTING[row.instrument]:
            return Reading(result, None)
        pair = raw["currency"] + REPORTING[row.instrument]
        rate = tape.rate(pair, day or row.published.date(), at, inclusive)
        if rate is None:
            return None
        return Reading(result * Decimal(rate.wire["factor"]), rate.token)
