"""Compute a contributor sheet and retain exact numbers for the variance tab."""

from collections import defaultdict
from decimal import localcontext
from statistics import median

from .calendar import parse_cell
from .clock import instant
from .metrics import MEASURES, show
from .pricing import price
from .registry import desk_for
from .tape import Tape


def select(candidates, group, rank, excluded, reason):
    groups = defaultdict(list)
    for row in candidates:
        groups[group(row)].append(row)
    selected = {}
    for key, rows in groups.items():
        winner = max(rows, key=rank)
        selected[key] = winner
        excluded.extend({"id": row.token, "reason": reason} for row in rows if row != winner)
    return selected


def summarize(tape, cell, cutoff, *, inclusive=True):
    omitted = []
    current = select(
        tape.events(cell, "estimate", cutoff, inclusive),
        lambda row: row.source, lambda row: row.sequence, omitted, "superseded",
    )
    desks = select(
        current.values(), lambda row: desk_for(row.source, cutoff, inclusive),
        lambda row: (row.published, row.token), omitted, "affiliate",
    )
    included = []
    values = []
    for desk, row in sorted(desks.items()):
        if row.wire["state"] == "withdrawn":
            reason = "withdrawn"
        elif cutoff - row.published > MEASURES[cell.metric].lifetime:
            reason = "stale"
        elif (reading := price(tape, row, cutoff, inclusive=inclusive)) is None:
            reason = "unpriced"
        else:
            values.append(reading.value)
            included.append({
                "desk": desk, "source": row.source, "id": row.token,
                "value": show(reading.value), "fx": reading.fx,
            })
            continue
        omitted.append({"id": row.token, "reason": reason})
    ready = len(values) >= 2
    with localcontext() as ctx:
        ctx.prec = 80
        middle = median(values) if ready else None
    return {
        "status": "ready" if ready else "thin" if values else "empty",
        "median": show(middle),
        "low": show(min(values)) if ready else None,
        "high": show(max(values)) if ready else None,
        "contributors": included,
        "excluded": sorted(omitted, key=lambda entry: entry["id"]),
    }, middle


def expectations(key, at):
    cell = parse_cell(key)
    cutoff = instant(at)
    sheet, _ = summarize(Tape([cell], cutoff), cell, cutoff)
    return sheet
