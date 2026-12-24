"""Definitions approved for the research desk's v2 reporting workbook."""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_EVEN, localcontext


@dataclass(frozen=True)
class Measure:
    factors: dict
    lifetime: timedelta
    monetary: bool


MEASURES = {
    "sales": Measure(
        {"unit": Decimal("0.000001"), "k": Decimal("0.001"), "m": Decimal(1)},
        timedelta(days=45), True,
    ),
    "eps": Measure(
        {"unit": Decimal(1), "cent": Decimal("0.01")},
        timedelta(days=21), True,
    ),
    "margin": Measure(
        {"ratio": Decimal(100), "pct": Decimal(1), "bp": Decimal("0.01")},
        timedelta(days=30), False,
    ),
}


def show(number, places=4):
    """Workbook cells are strings with a fixed number of decimal places."""
    if number is None:
        return None
    with localcontext() as ctx:
        ctx.prec = 80
        rounded = number.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_EVEN)
        if rounded == 0:
            rounded = abs(rounded)
        return format(rounded, "f")
