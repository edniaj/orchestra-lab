from django.db import transaction

from . import delivery
from .dispatch import check_open
from .errors import Refused
from .fleet import identify
from .models import Packet
from .protocol import decode


def selected_files(run):
    end = run.packets.filter(slot="end").first()
    if end is None:
        return None
    slots = [f"file/{name}/{end.body['seal'][name]}" for name in run.job.frames]
    files = {p.slot: p.body["file"] for p in run.packets.filter(slot__in=slots)}
    if len(files) == len(slots):
        return [files[key] for key in slots]


@transaction.atomic
def send(studio, machine, boot, at, job, number, data):
    run = identify(studio, machine, boot, job, number)
    receipt, slot, body = decode(data, run.job.frames)
    existing = run.packets.filter(receipt=receipt).first()
    if existing:
        if existing.body != body:
            raise Refused
        return "replay"
    check_open(run, at)
    if run.packets.filter(slot=slot).exists():
        raise Refused
    Packet.objects.create(run=run, slot=slot, receipt=receipt, at=at, body=body)
    if "fault" in body:
        run.state, files = "failed", None
    else:
        files = selected_files(run)
        if files is None:
            return "new"
        run.state = "finished"
    run.ended = at
    run.save(update_fields=["ended", "state"])
    if files:
        delivery.queue(run, at, files)
    return "new"
