from django.conf import settings
from django.http import HttpResponse, StreamingHttpResponse

from .exports import async_rows, release, rows
from .feed import FeedBusy, default_feed


def health(request):
    return HttpResponse(b"ready", content_type="text/plain")


class OrderDownload(StreamingHttpResponse):
    def __init__(self, cursor, stream):
        self.cursor = cursor
        super().__init__(stream, content_type="text/csv; charset=utf-8")
        self["Content-Disposition"] = 'attachment; filename="orders.csv"'

    def close(self):
        try:
            super().close()
        finally:
            # Covers cancellation before iteration and while the server sends.
            release(self.cursor)


def download(request):
    feed = getattr(settings, "ORDER_FEED", default_feed)
    try:
        cursor = feed.open()
    except FeedBusy:
        return HttpResponse(b"busy", status=503)
    stream = async_rows(cursor) if hasattr(request, "scope") else rows(cursor)
    return OrderDownload(cursor, stream)
