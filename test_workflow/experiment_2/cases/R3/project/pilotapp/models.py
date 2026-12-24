"""Farm journal. Production loaders and the read replica share these tables."""
from django.db import models


class Studio(models.Model):
    slug = models.SlugField(unique=True)
    dual_at = models.PositiveIntegerField(null=True)


class Job(models.Model):
    studio = models.ForeignKey(Studio, on_delete=models.CASCADE)
    code = models.SlugField()
    submitted = models.PositiveIntegerField()
    priority = models.IntegerField(default=0)
    lane = models.CharField(max_length=20, default="gpu")
    parents = models.JSONField(default=list)
    frames = models.JSONField()
    edition = models.CharField(max_length=20, default="preview")
    ttl = models.PositiveIntegerField(default=30)
    max_runs = models.PositiveIntegerField(default=3)
    delay = models.PositiveIntegerField(default=5)

    class Meta:
        unique_together = [("studio", "code")]


class Lease(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="runs")
    number = models.PositiveIntegerField()
    machine = models.SlugField()
    boot = models.SlugField()
    started = models.PositiveIntegerField()
    expires = models.PositiveIntegerField()
    state = models.CharField(max_length=12, default="running")
    ended = models.PositiveIntegerField(null=True)

    class Meta:
        unique_together = [("job", "number")]


class Pulse(models.Model):
    run = models.ForeignKey(Lease, on_delete=models.CASCADE, related_name="pulses")
    at = models.PositiveIntegerField()

    class Meta:
        unique_together = [("run", "at")]


class Packet(models.Model):
    run = models.ForeignKey(Lease, on_delete=models.CASCADE, related_name="packets")
    receipt = models.SlugField()
    slot = models.CharField(max_length=96)
    at = models.PositiveIntegerField()
    body = models.JSONField()

    class Meta:
        unique_together = [("run", "receipt"), ("run", "slot")]


class Review(models.Model):
    run = models.ForeignKey(Lease, on_delete=models.CASCADE, related_name="reviews")
    reader = models.SlugField()
    at = models.PositiveIntegerField()
    vote = models.CharField(max_length=12)

    class Meta:
        unique_together = [("run", "reader", "at")]


class Copy(models.Model):
    run = models.ForeignKey(Lease, on_delete=models.CASCADE, related_name="copies")
    position = models.PositiveIntegerField()
    payload = models.JSONField()
    tries = models.PositiveIntegerField(default=0)
    opened = models.PositiveIntegerField(null=True)
    confirmed = models.PositiveIntegerField(null=True)

    class Meta:
        unique_together = [("run", "position")]
