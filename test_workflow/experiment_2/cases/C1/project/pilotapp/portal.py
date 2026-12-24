"""Customer service snapshot. No preview of uncommitted relay rows."""

from .models import Document


def snapshot(order):
    lines = list(order.lines.order_by("code"))
    open_units = sum(row.open_units for row in lines)
    dispatched = sum(row.dispatched for row in lines)
    returned = sum(row.returned for row in lines)
    if open_units:
        state = "partial" if dispatched else "reserved"
    elif not dispatched:
        state = "cancelled"
    elif returned == dispatched:
        state = "returned"
    else:
        state = "fulfilled"
    documents = Document.objects.filter(packet__order=order, packet__applied=True)
    return {
        "order": order.code,
        "cursor": order.cursor,
        "state": state,
        "due": sum(doc.total for doc in documents),
        "currency": order.currency,
        "lines": [
            {
                "line": row.code, "open": row.open_units,
                "sent": row.dispatched, "void": row.cancelled, "back": row.returned,
            }
            for row in lines
        ],
    }
