import csv
from datetime import date

from django.core.paginator import InvalidPage, Paginator
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from . import reports
from .models import Store

PAGE_SIZE = 25
FIELDS = (
    "id",
    "reference",
    "sold_at",
    "gross_cents",
    "refund_cents",
    "net_cents",
    "tag_count",
)


def selection(request, store_id, day):
    store = get_object_or_404(Store, pk=store_id)
    try:
        business_date = date.fromisoformat(day)
    except ValueError as exc:
        raise Http404 from exc
    if day != business_date.isoformat():
        raise Http404
    return store, business_date, request.GET.get("tag", "")


@require_GET
def summary(request, store_id, day):
    store, day, tag = selection(request, store_id, day)
    return JsonResponse(reports.daily_summary(store, day, tag))


@require_GET
def detail(request, store_id, day):
    store, day, tag = selection(request, store_id, day)
    sales = reports.receipts(store, day, tag, request.GET.get("order", "newest"))
    paginator = Paginator(sales, PAGE_SIZE)
    try:
        page = paginator.page(request.GET.get("page", 1))
    except InvalidPage as exc:
        raise Http404 from exc
    return JsonResponse(
        {
            "page": page.number,
            "count": paginator.count,
            "rows": [reports.as_record(store, sale) for sale in page],
        }
    )


@require_GET
def download(request, store_id, day):
    store, day, tag = selection(request, store_id, day)
    sales = reports.export_sales(store, day, tag, request.GET.get("order", "newest"))
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="sales-{day}.csv"'
    writer = csv.DictWriter(response, fieldnames=FIELDS)
    writer.writeheader()
    for sale in sales:
        writer.writerow(reports.as_record(store, sale))
    return response
