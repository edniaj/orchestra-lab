from statistics import mean

from .calendar import parse_cell
from .clock import instant
from .metrics import show
from .pricing import price
from .registry import DESKS
from .tape import Tape


def summarize(tape, cell, cutoff):
    members = {}
    for row in tape.events(cell, "estimate", cutoff):
        members[row.source] = row
    included = []
    values = []
    for source, row in sorted(members.items()):
        if row.wire["state"] == "withdrawn":
            continue
        desk = DESKS[source][0][1]
        value, fx = price(tape, row, cutoff)
        values.append(value)
        included.append({
            "desk": desk, "source": source, "id": row.token,
            "value": show(value), "fx": fx,
        })
    return {
        "status": "ready" if values else "empty",
        "median": show(mean(values)) if values else None,
        "low": show(min(values, default=None)),
        "high": show(max(values, default=None)),
        "contributors": included,
        "excluded": [],
    }


def expectations(key, at):
    cell = parse_cell(key)
    cutoff = instant(at)
    return summarize(Tape([cell], cutoff), cell, cutoff)
