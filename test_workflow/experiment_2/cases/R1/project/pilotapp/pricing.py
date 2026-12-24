"""Map a source reading into the units on a coverage card."""

from decimal import Decimal
from typing import NamedTuple

from .calendar import REPORTING
from .metrics import MEASURES


class Reading(NamedTuple):
    value: Decimal
    fx: str | None


def currency_for(cell):
    return REPORTING[cell.ticker] if MEASURES[cell.metric].monetary else "-"


def price(tape, row, at):
    raw = row.wire
    spec = MEASURES[row.measure]
    result = Decimal(raw["amount"]) * spec.factors[raw["unit"]]
    if spec.monetary and raw["currency"] != REPORTING[row.instrument]:
        pair = raw["currency"] + REPORTING[row.instrument]
        rate = tape.rate(pair, row.published.date(), at)
        if rate:
            return Reading(result * Decimal(rate.wire["factor"]), rate.token)
    return Reading(result, None)
