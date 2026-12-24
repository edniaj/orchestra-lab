from django.contrib import admin

from . import checkout
from .models import LineItem, Order


class LineItemInline(admin.TabularInline):
    model = LineItem
    extra = 1


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    fields = ("reference", "delivery_note", "shipping_cents", "total_cents")
    readonly_fields = ("reference", "total_cents")
    inlines = (LineItemInline,)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_form(self, request, form, change):
        order = super().save_form(request, form, change)
        checkout.record_edit(order)
        return order

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        checkout.reprice(form.instance)
