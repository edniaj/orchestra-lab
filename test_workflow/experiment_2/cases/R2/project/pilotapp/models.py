"""Deployed Studio database. The bookings import owns the base programmes."""
from django.db import models


class Network(models.Model):
    slug = models.SlugField(unique=True)
    revision = models.PositiveIntegerField(default=0)


class Room(models.Model):
    network = models.ForeignKey(Network, on_delete=models.PROTECT)
    code = models.SlugField()
    zone = models.CharField(max_length=64)
    reset_minutes = models.PositiveIntegerField(default=0)
    first_bell = models.BooleanField(default=False)

    class Meta:
        unique_together = ("network", "code")


class Series(models.Model):
    network = models.ForeignKey(Network, on_delete=models.PROTECT)
    code = models.SlugField()
    version = models.PositiveIntegerField(default=1)
    # Import drops duplicate weekday numbers. List order isn't significant.
    first = models.DateField()
    weekdays = models.JSONField()
    stride = models.PositiveIntegerField(default=1)
    count = models.PositiveIntegerField()
    zone = models.CharField(max_length=64, blank=True, default="")
    room = models.ForeignKey(Room, on_delete=models.PROTECT)
    wall = models.TimeField()
    minutes = models.PositiveIntegerField()

    class Meta:
        unique_together = ("network", "code")


class Pattern(models.Model):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name="patterns")
    slot = models.PositiveIntegerField()
    room = models.ForeignKey(Room, on_delete=models.PROTECT)
    wall = models.TimeField()
    minutes = models.PositiveIntegerField()

    class Meta:
        unique_together = ("series", "slot")


class Pin(models.Model):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name="pins")
    slot = models.PositiveIntegerField()
    # A NULL local day is the archive's cancellation marker.
    day = models.DateField(null=True)
    wall = models.TimeField(null=True)
    room = models.ForeignKey(Room, on_delete=models.PROTECT, null=True)
    minutes = models.PositiveIntegerField(null=True)

    class Meta:
        unique_together = ("series", "slot")


class Receipt(models.Model):
    network = models.ForeignKey(Network, on_delete=models.CASCADE)
    device = models.CharField(max_length=64)
    ticket = models.CharField(max_length=64)
    command = models.JSONField()
    reply = models.JSONField()

    class Meta:
        unique_together = ("network", "device", "ticket")


class Change(models.Model):
    network = models.ForeignKey(Network, on_delete=models.CASCADE)
    revision = models.PositiveIntegerField()
    position = models.PositiveIntegerField()
    before = models.JSONField(null=True)
    after = models.JSONField(null=True)

    class Meta:
        unique_together = ("network", "revision", "position")


class Wakeup(models.Model):
    network = models.ForeignKey(Network, on_delete=models.CASCADE)
    revision = models.PositiveIntegerField()
    room_code = models.SlugField()
    drops = models.JSONField()
    refresh = models.JSONField()
    attempts = models.PositiveIntegerField(default=0)
    delivered = models.BooleanField(default=False)

    class Meta:
        unique_together = ("network", "revision", "room_code")
