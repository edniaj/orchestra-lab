from django.db import transaction
from django.db.models import F

from .errors import Refused
from .fleet import assignment, identify
from .models import Copy, Job, Lease, Pulse


def sweep(studio, at):
    return Lease.objects.filter(
        job__studio=studio, state="running", expires__lte=at,
    ).update(state="lost", ended=F("expires"))


def retry_at(run):
    return run.ended + run.job.delay * (2 ** (run.number - 1))


@transaction.atomic
def claim(studio, machine, boot, at, lanes):
    sweep(studio, at)
    current = Lease.objects.select_related("job").filter(
        job__studio=studio, machine=machine, state="running",
    ).first()
    if current:
        return assignment(current) if current.boot == boot else None

    public = set(Copy.objects.filter(
        run__job__studio=studio, confirmed__lte=at, payload__has_key="index",
    ).values_list("run__job__code", flat=True))
    jobs = Job.objects.filter(studio=studio, lane__in=lanes, submitted__lte=at)
    for job in jobs.prefetch_related("runs").order_by("-priority", "submitted", "code"):
        if not public.issuperset(job.parents):
            continue
        last = max(job.runs.all(), key=lambda r: r.number, default=None)
        if last and (last.state in {"running", "finished"} or last.number >= job.max_runs
                     or retry_at(last) > at):
            continue
        run = Lease.objects.create(
            job=job, number=last.number + 1 if last else 1, machine=machine, boot=boot,
            started=at, expires=at + job.ttl,
        )
        return assignment(run)


def check_open(run, at):
    if run.state != "running" or at >= run.expires:
        raise Refused


@transaction.atomic
def pulse(studio, machine, boot, at, job, number):
    run = identify(studio, machine, boot, job, number)
    check_open(run, at)
    Pulse.objects.get_or_create(run=run, at=at)
    run.expires = at + run.job.ttl
    run.save(update_fields=["expires"])
    return run.expires
