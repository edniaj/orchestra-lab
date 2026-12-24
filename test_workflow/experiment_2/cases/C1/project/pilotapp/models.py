"""Shared tables used by checkout, receiving, the invoice spool and reporting."""

from django.db import models


class Shop(models.Model):
    code = models.SlugField(primary_key=True)
    zone = models.CharField(max_length=80)


class Order(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT)
    code = models.SlugField()
    program = models.CharField(max_length=20, default="retail")
    currency = models.CharField(max_length=3, default="EUR")
    freight = models.PositiveBigIntegerField()
    cursor = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("shop", "code")


class Line(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="lines")
    code = models.SlugField()
    sku = models.CharField(max_length=50)
    ordered = models.PositiveIntegerField()
    gross = models.PositiveBigIntegerField()
    tax = models.PositiveBigIntegerField()
    dispatched = models.PositiveIntegerField(default=0)
    cancelled = models.PositiveIntegerField(default=0)
    returned = models.PositiveIntegerField(default=0)

    @property
    def open_units(self):
        return self.ordered - self.dispatched - self.cancelled

    class Meta:
        unique_together = ("order", "code")


class Bin(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT)
    sku = models.CharField(max_length=50)
    depot = models.SlugField()
    priority = models.PositiveIntegerField()
    on_hand = models.PositiveIntegerField()
    held = models.PositiveIntegerField(default=0)
    quarantine = models.PositiveIntegerField(default=0)

    @property
    def free(self):
        return self.on_hand - self.held

    class Meta:
        unique_together = ("shop", "sku", "depot")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(held__lte=models.F("on_hand")),
                name="stock_covers_all_holds",
            )
        ]


class Hold(models.Model):
    line = models.ForeignKey(Line, on_delete=models.PROTECT, related_name="holds")
    bin = models.ForeignKey(Bin, on_delete=models.PROTECT, related_name="allocations")
    rank = models.PositiveIntegerField()
    units = models.PositiveIntegerField()
    dispatched = models.PositiveIntegerField(default=0)
    cancelled = models.PositiveIntegerField(default=0)
    returned = models.PositiveIntegerField(default=0)

    @property
    def remaining(self):
        return self.units - self.dispatched - self.cancelled

    class Meta:
        unique_together = (("line", "rank"), ("line", "bin"))


class Packet(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="packets")
    event = models.SlugField()
    seq = models.PositiveIntegerField()
    at = models.DateTimeField()
    op = models.CharField(max_length=16)
    body = models.JSONField()
    applied = models.BooleanField(default=False)

    class Meta:
        unique_together = (("order", "seq"), ("order", "event"))


class Movement(models.Model):
    packet = models.ForeignKey(Packet, on_delete=models.PROTECT, related_name="moves")
    hold = models.ForeignKey(Hold, on_delete=models.PROTECT, related_name="moves")
    start = models.PositiveIntegerField()
    units = models.PositiveIntegerField()
    origin = models.ForeignKey(
        "self", null=True, on_delete=models.PROTECT, related_name="receipts"
    )

    class Meta:
        unique_together = ("packet", "hold")


class Document(models.Model):
    packet = models.OneToOneField(Packet, on_delete=models.PROTECT, related_name="document")
    goods = models.BigIntegerField()
    tax = models.BigIntegerField()
    freight = models.BigIntegerField()
    sent = models.BooleanField(default=False)
    archived = models.BooleanField(default=False)

    @property
    def total(self):
        return self.goods + self.freight
