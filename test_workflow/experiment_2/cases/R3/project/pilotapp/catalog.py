"""Planner input from the editorial system."""
from pathlib import Path
import json

from django.db import transaction

from .models import Job


@transaction.atomic
def import_plan(studio, filename):
    jobs = []
    for line in (Path(__file__).parent / "data" / filename).read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        if row.pop("studio") == studio.slug:
            jobs.append(Job(studio=studio, **row))
    return Job.objects.bulk_create(jobs)
