"""Night shift reads one packed ndjson record per parcel scan."""

import json

from . import intake


def forward(shop, records):
    for raw in records:
        record = json.loads(raw)
        yield intake.receive(shop, record["ref"], record["payload"])
