"""Batch reader shared by live inquiries, frozen sheets and publication jobs."""

from collections import defaultdict
from datetime import timedelta

from django.db.models import Q

from .calendar import Cell, REPORTING
from .clock import day
from .models import Packet


def visible(row, at, inclusive=True):
    gate = max(row.published, row.received, row.hold or row.published)
    return gate < at or (inclusive and gate == at)


class Tape:
    def __init__(self, cells, through):
        self.items = defaultdict(list)
        self.fixes = defaultdict(list)
        if not cells:
            return
        cells = set(cells)
        requested = Q()
        for ticker in {cell.ticker for cell in cells}:
            requested |= Q(
                instrument=ticker,
                bucket__in={cell.fiscal for cell in cells if cell.ticker == ticker},
                measure__in={cell.metric for cell in cells if cell.ticker == ticker},
            )
        eligible = Packet.objects.filter(
            Q(hold__isnull=True) | Q(hold__lte=through),
            published__lte=through, received__lte=through,
        )
        pairs = set()
        for row in eligible.filter(requested).exclude(kind="fix"):
            cell = Cell(row.instrument, row.bucket, row.measure)
            if cell in cells:
                self.items[cell, row.kind].append(row)
                currency = row.wire.get("currency")
                native = REPORTING[cell.ticker]
                if currency and currency not in {"-", native}:
                    pairs.add(currency + native)
        if pairs:
            for row in eligible.filter(kind="fix", instrument__in=pairs):
                self.fixes[row.instrument].append((day(row.bucket), row))

    def events(self, cell, kind, at, inclusive=True):
        return [row for row in self.items[cell, kind] if visible(row, at, inclusive)]

    def rate(self, pair, valuation_day, at, inclusive=True):
        candidates = (
            row for effective, row in self.fixes[pair]
            if timedelta(0) <= valuation_day - effective <= timedelta(days=3)
            and visible(row, at, inclusive)
        )
        return max(candidates, key=lambda row: (row.bucket, row.sequence), default=None)
