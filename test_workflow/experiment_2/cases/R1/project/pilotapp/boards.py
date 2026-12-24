"""Publish a watch list for the distributable edition archive."""

import re

from .calendar import parse_cell
from .clock import instant, stamp
from .models import Edition
from .outcomes import comparison


def publish(board, keys, at):
    if not isinstance(board, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", board):
        raise ValueError("Bad board name")
    cutoff = instant(at)
    rows = [comparison(parse_cell(key).key, at) for key in keys]
    result = {
        "board": board,
        "number": 1,
        "as_of": stamp(cutoff),
        "rows": rows,
        "changed": [row["key"] for row in rows],
        "removed": [],
    }
    Edition.objects.update_or_create(
        board=board, number=1, defaults={"cutoff": cutoff, "manifest": result},
    )
    return result
