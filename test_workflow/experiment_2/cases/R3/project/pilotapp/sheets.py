from .models import Job


def line(job):
    row = {"job": job.code, "number": 0, "state": "ready", "wake": None,
           "waiting": [], "received": 0, "stored": 0}
    run = job.runs.order_by("-number").first()
    if run is None:
        return row
    row["number"] = run.number
    row["state"] = run.state
    row["received"] = sum(p.body["file"]["bytes"] for p in run.packets.all() if "file" in p.body)
    row["stored"] = sum(c.payload["file"]["bytes"] for c in run.copies.exclude(confirmed=None)
                        if "file" in c.payload)
    if run.state == "running":
        row["wake"] = run.expires
    elif run.state == "finished":
        row["state"] = "copying" if run.copies.filter(confirmed=None).exists() else "public"
    return row


def download(studio, at):
    jobs = Job.objects.filter(studio=studio).order_by("code")
    return {"as_of": at, "rows": [line(job) for job in jobs]}
