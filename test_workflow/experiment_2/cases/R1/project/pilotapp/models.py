"""Shared tables used by the importer, reconciliation jobs and publication API."""

from django.db import models


class Packet(models.Model):
    token = models.CharField(max_length=64, primary_key=True)
    kind = models.CharField(max_length=12)
    source = models.CharField(max_length=20)
    instrument = models.CharField(max_length=12)
    bucket = models.CharField(max_length=12)
    measure = models.CharField(max_length=12)
    sequence = models.PositiveIntegerField()
    published = models.DateTimeField()
    received = models.DateTimeField()
    hold = models.DateTimeField(null=True)
    # Partner payload as received, including its own period notation.
    wire = models.JSONField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "source", "instrument", "bucket", "measure", "sequence"],
                name="partner_slot",
            )
        ]
        indexes = [
            models.Index(fields=["instrument", "bucket", "measure"]),
            models.Index(fields=["received", "kind"]),
        ]


class Edition(models.Model):
    board = models.CharField(max_length=32)
    number = models.PositiveIntegerField()
    cutoff = models.DateTimeField()
    manifest = models.JSONField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["board", "number"], name="board_copy"),
            models.UniqueConstraint(fields=["board", "cutoff"], name="board_cut"),
        ]
