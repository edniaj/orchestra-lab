from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import BigIntegerField, Count, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce

from .models import Refund, Sale


def daily_sales(store, day, tag):
    start = datetime.combine(day, time.min, tzinfo=ZoneInfo(store.zone))
    sales = Sale.objects.filter(
        store=store,
        paid=True,
        sold_at__gte=start,
        sold_at__lt=start + timedelta(days=1),
    )
    if tag:
        sales = sales.filter(tags__name=tag)
    return sales


def daily_summary(store, day, tag):
    sales = daily_sales(store, day, tag)
    totals = sales.aggregate(
        count=Count("pk"), gross_cents=Sum("gross_cents", default=0)
    )
    refunds = Refund.objects.filter(sale__in=sales, posted=True)
    totals["refund_cents"] = refunds.aggregate(total=Sum("amount_cents", default=0))[
        "total"
    ]
    totals["tag_count"] = Sale.tags.through.objects.filter(sale__in=sales).count()
    totals["net_cents"] = totals["gross_cents"] - totals["refund_cents"]
    return totals


def receipts(store, day, tag, order):
    refunds = (
        Refund.objects.filter(sale_id=OuterRef("pk"), posted=True)
        .values("sale_id")
        .annotate(total=Sum("amount_cents"))
        .values("total")
    )
    links = (
        Sale.tags.through.objects.filter(sale_id=OuterRef("pk"))
        .values("sale_id")
        .annotate(total=Count("pk"))
        .values("total")
    )
    sales = daily_sales(store, day, tag).annotate(
        refund_cents=Coalesce(Subquery(refunds), 0, output_field=BigIntegerField()),
        tag_count=Coalesce(Subquery(links), 0),
    )
    return sales.order_by("sold_at" if order == "oldest" else "-sold_at", "pk")


def export_sales(store, day, tag, order):
    return receipts(store, day, tag, order).iterator()


def as_record(store, sale):
    return {
        "id": sale.pk,
        "reference": sale.reference,
        "sold_at": sale.sold_at.astimezone(ZoneInfo(store.zone)).isoformat(),
        "gross_cents": sale.gross_cents,
        "refund_cents": sale.refund_cents,
        "net_cents": sale.gross_cents - sale.refund_cents,
        "tag_count": sale.tag_count,
    }
