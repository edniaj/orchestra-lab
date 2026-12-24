"""Acceptance service for pull jobs and manual repair batches."""

from .models import Packet
from .wire import decode


class Rejected(ValueError):
    """The supplier can repair and retry this entire batch."""


def ingest(packets):
    inserted = replayed = 0
    for raw in packets:
        try:
            item = decode(raw)
        except ValueError as exc:
            raise Rejected(str(exc)) from exc
        if Packet.objects.filter(pk=item.token).exists():
            replayed += 1
            continue
        _, created = Packet.objects.get_or_create(
            source=item.source, kind=item.kind, instrument=item.instrument,
            bucket=item.bucket, measure=item.measure, sequence=item.sequence,
            defaults={
                "published": item.published,
                "received": item.received,
                "hold": item.hold,
                "wire": raw,
                "token": item.token,
            },
        )
        inserted += int(created)
        replayed += int(not created)
    return {"inserted": inserted, "replayed": replayed}
