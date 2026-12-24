from . import delivery
from .errors import Refused
from .fleet import identify
from .models import Packet
from .protocol import decode


def send(studio, machine, boot, at, job, number, data):
    run = identify(studio, machine, boot, job, number)
    receipt, slot, body = decode(data, run.job.frames)
    if run.packets.filter(receipt=receipt).exists():
        return "replay"
    if run.state != "running":
        raise Refused
    Packet.objects.update_or_create(run=run, slot=slot, defaults={
        "receipt": receipt, "at": at, "body": body,
    })
    if "fault" in body:
        run.state = "failed"
    elif "seal" in body:
        files = {}
        for row in run.packets.filter(slot__startswith="file/").order_by("pk"):
            item = row.body["file"]
            files[item["name"]] = item
        if not set(run.job.frames) <= files.keys():
            return "new"
        run.state = "finished"
        delivery.queue(run, at, [files[name] for name in run.job.frames])
    else:
        return "new"
    run.ended = at
    run.save()
    return "new"
