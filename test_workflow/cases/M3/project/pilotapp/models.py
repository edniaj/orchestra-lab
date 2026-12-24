from django.db import models


class Item(models.Model):
    store = models.CharField(max_length=24)
    title = models.CharField(max_length=120)
    archived = models.BooleanField(default=False)
    sku = models.CharField(max_length=48)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["store", "sku"],
                condition=models.Q(archived=False),
                name="catalog_active_sku",
            )
        ]


class Stock(models.Model):
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    bin = models.CharField(max_length=16)
    units = models.IntegerField()
