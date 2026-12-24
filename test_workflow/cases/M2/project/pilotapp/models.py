from django.db import models


class Store(models.Model):
    name = models.CharField(max_length=80)
    zone = models.CharField(max_length=64)


class Tag(models.Model):
    name = models.CharField(max_length=64, unique=True)


class Sale(models.Model):
    store = models.ForeignKey(Store, on_delete=models.PROTECT)
    reference = models.CharField(max_length=120)
    sold_at = models.DateTimeField()
    paid = models.BooleanField(default=True)
    gross_cents = models.PositiveBigIntegerField()
    tags = models.ManyToManyField(Tag, blank=True)

    class Meta:
        indexes = [models.Index(fields=["store", "paid", "sold_at"])]


class Refund(models.Model):
    sale = models.ForeignKey(Sale, related_name="refunds", on_delete=models.CASCADE)
    amount_cents = models.PositiveBigIntegerField()
    created_at = models.DateTimeField()
    posted = models.BooleanField(default=False)
