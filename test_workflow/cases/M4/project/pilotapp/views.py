from django.conf import settings
from django.http import HttpResponse, StreamingHttpResponse

from .exports import async_rows, rows
from .feed import FeedBusy, default_feed


def health(request):
    return HttpResponse(b"ready", content_type="text/plain")


def download(request):
    feed = getattr(settings, "ORDER_FEED", default_feed)
    try:
        cursor = feed.open()
    except FeedBusy:
        return HttpResponse(b"busy", status=503)
    stream = async_rows(cursor) if hasattr(request, "scope") else rows(cursor)
    response = StreamingHttpResponse(stream, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="orders.csv"'
    return response
