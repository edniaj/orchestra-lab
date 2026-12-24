"""Publish and replay immutable numbered editions of a coverage list."""

import re

from django.db import transaction

from .calendar import parse_cell
from .clock import instant, stamp
from .models import Edition
from .outcomes import compare
from .tape import Tape


def _contents(row):
    return {name: value for name, value in row.items() if name != "as_of"}


@transaction.atomic
def publish(board, keys, at):
    if not isinstance(board, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", board):
        raise ValueError("Bad board name")
    cutoff = instant(at)
    cells = sorted({parse_cell(key) for key in keys}, key=lambda cell: cell.key)
    history = Edition.objects.filter(board=board)
    saved = history.filter(cutoff=cutoff).first()
    if saved:
        if [row["key"] for row in saved.manifest["rows"]] != [cell.key for cell in cells]:
            raise ValueError("Different selection for an issued cut")
        return saved.manifest
    previous = history.order_by("-number").first()
    if previous and previous.cutoff > cutoff:
        raise ValueError("Cannot insert a historical edition")

    prior_rows = previous.manifest["rows"] if previous else []
    prior = {row["key"]: _contents(row) for row in prior_rows}
    tape = Tape(cells, cutoff)
    rows = [compare(tape, cell, cutoff) for cell in cells]
    result = {
        "board": board,
        "number": previous.number + 1 if previous else 1,
        "as_of": stamp(cutoff),
        "rows": rows,
        "changed": [row["key"] for row in rows if prior.get(row["key"]) != _contents(row)],
        "removed": sorted(set(prior) - {cell.key for cell in cells}),
    }
    Edition.objects.create(
        board=board, number=result["number"], cutoff=cutoff, manifest=result,
    )
    return result
