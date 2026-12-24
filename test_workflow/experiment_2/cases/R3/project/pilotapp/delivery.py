from . import depot
from .models import Copy


def key(item):
    return item.run.job.studio.slug, item.run.job.code, item.run.number, item.position


def queue(run, at, files):
    payloads = [{"index": files}] + [{"file": f} for f in files]
    for position, payload in enumerate(payloads):
        Copy.objects.create(run=run, position=position, payload=payload)
    flush(run.job.studio, at, len(payloads))


def flush(studio, at, budget):
    sent = 0
    pending = Copy.objects.filter(run__job__studio=studio, confirmed=None)
    for item in pending.order_by("pk")[:budget]:
        item.tries += 1
        try:
            depot.put(key(item), item.payload)
        except depot.Offline:
            item.save()
            break
        item.confirmed = at
        item.save()
        sent += 1
    return sent
