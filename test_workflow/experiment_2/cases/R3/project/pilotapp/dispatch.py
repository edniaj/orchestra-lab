from .errors import Refused
from .fleet import assignment, identify
from .models import Job, Lease, Pulse


def sweep(studio, at):
    return Lease.objects.filter(
        job__studio=studio, state="running", expires__lt=at,
    ).update(state="lost", ended=at)


def claim(studio, machine, boot, at, lanes):
    jobs = Job.objects.filter(studio=studio, lane__in=lanes, submitted__lte=at)
    for job in jobs.order_by("-priority", "pk"):
        last = job.runs.order_by("-number").first()
        if last and last.state in {"running", "finished"}:
            continue
        run = Lease.objects.create(
            job=job, number=last.number + 1 if last else 1, machine=machine, boot=boot,
            started=at, expires=at + job.ttl,
        )
        return assignment(run)


def pulse(studio, machine, boot, at, job, number):
    run = identify(studio, machine, boot, job, number)
    if run.state != "running":
        raise Refused
    Pulse.objects.get_or_create(run=run, at=at)
    run.expires += run.job.ttl
    run.save()
    return run.expires
