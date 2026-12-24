"""Acceptance service for pull jobs and manual repair batches."""

from django.db import IntegrityError, transaction

from .models import Packet
from .wire import decode


class Rejected(ValueError):
    """The supplier can repair and retry this entire batch."""


@transaction.atomic
def ingest(packets):
    inserted = replayed = 0
    for raw in packets:
        try:
            item = decode(raw)
        except ValueError as exc:
            raise Rejected(str(exc)) from exc
        old = Packet.objects.filter(pk=item.token).first()
        if old is not None:
            if old.wire != item.wire:
                raise Rejected("Archive ID reused with changed content")
            replayed += 1
            continue
        try:
            item.save(force_insert=True)
        except IntegrityError as exc:
            raise Rejected("Conflicting partner slot") from exc
        inserted += 1
    return {"inserted": inserted, "replayed": replayed}
