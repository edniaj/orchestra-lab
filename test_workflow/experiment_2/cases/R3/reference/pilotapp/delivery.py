from django.db import transaction

from . import depot
from .models import Copy
from .readings import cleared


def key(item):
    return item.run.job.studio.slug, item.run.job.code, item.run.number, item.position


def queue(run, at, files):
    payloads = [{"file": f} for f in files] + [{"index": files}]
    Copy.objects.bulk_create([
        Copy(run=run, position=i, payload=p) for i, p in enumerate(payloads)
    ])
    transaction.on_commit(lambda: _pass(run.job.studio, at, len(payloads), run.pk))


def flush(studio, at, budget):
    return _pass(studio, at, budget)


def _pass(studio, at, budget, only=None):
    pending = Copy.objects.select_related("run__job__studio").filter(
        run__job__studio=studio, confirmed=None,
    )
    if only is not None:
        pending = pending.filter(run_id=only)
    groups = {}
    for item in pending.order_by("position"):
        groups.setdefault(item.run_id, []).append(item)

    sent = 0
    for _ in range(budget):
        ready = []
        for group in groups.values():
            head = group[0]
            if "index" in head.payload and head.opened is None:
                if not cleared(head.run.job, at, head.run.reviews.all()):
                    continue
            ready.append(head)
        if not ready:
            break
        item = min(ready, key=lambda c: (c.tries, c.run.ended, c.run.job.code, c.run.number))
        item.tries += 1
        if item.opened is None:
            item.opened = at
        item.save(update_fields=["tries", "opened"])
        try:
            depot.put(key(item), item.payload)
        except depot.Offline:
            del groups[item.run_id]
            continue
        item.confirmed = at
        item.save(update_fields=["confirmed"])
        sent += 1
        group = groups[item.run_id]
        group.pop(0)
        if not group:
            del groups[item.run_id]
    return sent
