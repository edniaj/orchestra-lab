"""Daily issued documents in the shop's business calendar."""

import csv
import io
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from .models import Document


HEADER = ("shop", "order", "seq", "event", "issued", "currency",
          "goods", "tax", "freight", "total")


def render(store, day):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(HEADER)
    zone = ZoneInfo(store.zone)
    start = datetime.combine(day, time.min, tzinfo=zone)
    rows = (
        Document.objects.filter(
            packet__order__shop=store, packet__applied=True,
            packet__at__gte=start, packet__at__lt=start + timedelta(days=1),
        )
        .select_related("packet__order")
        .order_by("packet__at", "packet__order__code", "packet__seq")
    )
    for row in rows.iterator():
        event = row.packet
        order = event.order
        writer.writerow([
            store.pk, order.code, event.seq, event.event,
            event.at.astimezone(zone).isoformat(),
            order.currency, row.goods, row.tax, row.freight, row.total,
        ])
    return output.getvalue().encode("utf-8")
