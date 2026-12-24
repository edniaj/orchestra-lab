from django.core.validators import MinValueValidator
from django.db import models


class Order(models.Model):
    reference = models.CharField(max_length=32, unique=True, editable=False)
    delivery_note = models.CharField(max_length=100)
    shipping_cents = models.PositiveIntegerField()
    total_cents = models.PositiveBigIntegerField(default=0, editable=False)

    def __str__(self):
        return self.reference


class LineItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    sku = models.CharField(max_length=30)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_cents = models.PositiveIntegerField()

    def __str__(self):
        return self.sku
