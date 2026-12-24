from .errors import Refused
from .models import Lease, Review


def record(studio, job, number, reader, at, vote):
    try:
        run = Lease.objects.get(job__studio=studio, job__code=job, number=number)
    except Lease.DoesNotExist:
        raise Refused from None
    _, created = Review.objects.get_or_create(
        run=run, reader=reader, at=at, defaults={"vote": vote},
    )
    return "new" if created else "replay"


def cleared(job, at, reviews):
    return job.edition != "master" or any(r.vote == "pass" for r in reviews)
