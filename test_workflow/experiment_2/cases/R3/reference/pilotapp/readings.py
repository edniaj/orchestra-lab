from django.db import transaction

from .errors import Invalid, Refused
from .models import Lease, Review


@transaction.atomic
def record(studio, job, number, reader, at, vote):
    if vote not in ("pass", "hold"):
        raise Invalid
    try:
        run = Lease.objects.get(job__studio=studio, job__code=job, number=number)
    except Lease.DoesNotExist:
        raise Refused from None
    prior = run.reviews.filter(reader=reader, at=at).first()
    if prior:
        if prior.vote != vote:
            raise Refused
        return "replay"
    if run.state != "finished" or run.copies.filter(
        position=len(run.job.frames), opened__isnull=False,
    ).exists():
        raise Refused
    Review.objects.create(run=run, reader=reader, at=at, vote=vote)
    return "new"


def cleared(job, at, reviews):
    if job.edition == "proxy":
        return True
    change = job.studio.dual_at
    if change is not None and at >= change:
        required = 2
    elif job.edition == "master":
        required = 1
    else:
        return True
    votes = {}
    for row in sorted(reviews, key=lambda v: v.at):
        if row.at <= at:
            votes[row.reader] = row.vote
    return len(votes) >= required and "hold" not in votes.values()
