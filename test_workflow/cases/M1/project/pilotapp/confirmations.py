"""In-process stand-in for the store's external delivery queue."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Confirmation:
    store: str
    order_id: int
    total_cents: int


deliveries = []


def enqueue(message):
    deliveries.append(message)
