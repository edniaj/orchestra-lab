"""Event reader used by the coverage cards."""

from collections import defaultdict

from .calendar import Cell
from .models import Packet


class Tape:
    def __init__(self, cells, through):
        self.items = defaultdict(list)
        self.fixes = defaultdict(list)
        for row in Packet.objects.filter(published__lte=through).order_by("published", "token"):
            if row.kind == "fix":
                self.fixes[row.instrument].append(row)
            else:
                cell = Cell(row.instrument, row.bucket, row.measure)
                if cell in cells:
                    self.items[cell, row.kind].append(row)

    def events(self, cell, kind, at):
        return [row for row in self.items[cell, kind] if row.published <= at]

    def rate(self, pair, day, at):
        candidates = [row for row in self.fixes[pair] if row.published <= at]
        if not candidates:
            return None
        return candidates[-1]
