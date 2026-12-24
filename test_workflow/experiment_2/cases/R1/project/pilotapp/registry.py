"""Desk ownership history. Keep prior names for replay."""

from .calendar import records
from .clock import instant


def _load():
    desks = {}
    for row in records("partners.csv"):
        pair = instant(row["since"]), row["desk"]
        desks.setdefault(row["source"], []).append(pair)
    return {source: sorted(entries) for source, entries in desks.items()}


DESKS = _load()


def desk_for(source, cutoff, inclusive=True):
    choices = [desk for since, desk in DESKS[source]
               if since < cutoff or (since == cutoff and inclusive)]
    if not choices:
        raise ValueError("Source not yet active")
    return choices[-1]
