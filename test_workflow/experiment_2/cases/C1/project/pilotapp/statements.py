"""Internal UTC daybook v1, also used by the finance dashboard."""

import csv
import io

from .models import Document


HEADER = ("shop", "order", "seq", "event", "issued", "currency",
          "goods", "tax", "freight", "total")


def render(store, day):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(HEADER)
    rows = Document.objects.filter(
        packet__order__shop=store, packet__at__date=day, sent=True
    ).order_by("pk")
    for row in rows:
        event = row.packet
        order = event.order
        writer.writerow([
            store.pk, order.code, event.seq, event.event, event.at.isoformat(),
            order.currency, row.goods, row.tax, row.freight, row.total,
        ])
    return output.getvalue().encode("utf-8")
