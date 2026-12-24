from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Count, Q, Sum

from .models import Sale


def paid_sales(store, tag):
    sales = Sale.objects.filter(store=store, paid=True)
    if tag:
        sales = sales.filter(tags__name=tag)
    return sales


def daily_summary(store, day, tag):
    sales = paid_sales(store, tag).filter(sold_at__date=day)
    totals = sales.aggregate(
        count=Count("pk"),
        gross_cents=Sum("gross_cents", default=0),
        refund_cents=Sum(
            "refunds__amount_cents", filter=Q(refunds__posted=True), default=0
        ),
        tag_count=Count("tags"),
    )
    totals["net_cents"] = totals["gross_cents"] - totals["refund_cents"]
    return totals


def receipts(store, day, tag, order):
    start = datetime.combine(day, time.min, tzinfo=ZoneInfo(store.zone))
    sales = paid_sales(store, tag).filter(
        sold_at__range=(start, start + timedelta(days=1))
    )
    return sales.order_by("sold_at" if order == "oldest" else "-sold_at")


def export_sales(store, day, tag, order):
    sales = paid_sales(store, tag).filter(sold_at__date=day)
    return sales.order_by("sold_at" if order == "oldest" else "-sold_at")


def as_record(store, sale):
    refund = sale.refunds.filter(posted=True).aggregate(
        total=Sum("amount_cents", default=0)
    )["total"]
    return {
        "id": sale.pk,
        "reference": sale.reference,
        "sold_at": sale.sold_at.astimezone(ZoneInfo(store.zone)).isoformat(),
        "gross_cents": sale.gross_cents,
        "refund_cents": refund,
        "net_cents": sale.gross_cents - refund,
        "tag_count": sale.tags.count(),
    }
