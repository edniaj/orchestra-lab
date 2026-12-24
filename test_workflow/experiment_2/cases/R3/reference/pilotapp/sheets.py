from django.db.models import Prefetch

from .dispatch import retry_at
from .models import Job, Lease
from .readings import cleared


def outcome(run, at):
    if run.ended is None or run.ended > at:
        last = max((p.at for p in run.pulses.all() if p.at <= at), default=run.started)
        expiry = last + run.job.ttl
        if at < expiry:
            return "running", expiry
        # Housekeeping can run well after the rental clock has stopped.
        run.ended = expiry
    if run.state == "finished" and run.ended <= at:
        copies = sorted(run.copies.all(), key=lambda c: c.position)
        if any(c.confirmed is None or c.confirmed > at for c in copies[:-1]):
            return "copying", None
        index = copies[-1]
        if index.confirmed is not None and index.confirmed <= at:
            return "public", None
        if (index.opened is not None and index.opened <= at
                or cleared(run.job, at, run.reviews.all())):
            return "publishing", None
        return "review", None
    if run.number >= run.job.max_runs:
        return "exhausted", None
    due = retry_at(run)
    return ("ready", None) if at >= due else ("retry", due)


def line(job, at):
    runs = list(job.runs.all())
    state, wake = outcome(runs[-1], at) if runs else ("ready", None)
    incoming = sum(p.body["file"]["bytes"] for r in runs for p in r.packets.all()
                   if p.at <= at and "file" in p.body)
    stored = sum(c.payload["file"]["bytes"] for r in runs for c in r.copies.all()
                 if c.confirmed is not None and c.confirmed <= at and "file" in c.payload)
    return {"job": job.code, "number": runs[-1].number if runs else 0, "state": state,
            "wake": wake, "received": incoming, "stored": stored}


def download(studio, at):
    runs = Lease.objects.filter(started__lte=at).order_by("number").prefetch_related(
        "pulses", "packets", "copies", "reviews",
    )
    jobs = Job.objects.filter(studio=studio, submitted__lte=at).select_related("studio")
    jobs = list(jobs.order_by("code").prefetch_related(Prefetch("runs", queryset=runs)))
    rows = [line(job, at) for job in jobs]
    public = {row["job"] for row in rows if row["state"] == "public"}
    for row, job in zip(rows, jobs):
        row["waiting"] = sorted(set(job.parents) - public)
        if row["waiting"] and row["number"] == 0:
            row["state"] = "blocked"
    return {"as_of": at, "rows": rows}
