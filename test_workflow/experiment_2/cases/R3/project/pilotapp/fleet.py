from .errors import Refused
from .models import Lease


def assignment(run):
    return {
        "job": run.job.code,
        "number": run.number,
        "frames": run.job.frames,
        "expires": run.expires,
    }


def identify(studio, machine, boot, job, number):
    try:
        return Lease.objects.select_related("job__studio").get(
            job__studio=studio, job__code=job, number=number, machine=machine, boot=boot,
        )
    except Lease.DoesNotExist:
        raise Refused from None
