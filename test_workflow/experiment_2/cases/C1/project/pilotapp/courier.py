"""In-memory stand-in for the invoice gateway used by the dispatch service."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Advice:
    shop: str
    order: str
    event: str
    currency: str
    goods: int
    tax: int
    freight: int


class Unavailable(Exception):
    pass


deliveries = []


def publish(advice):
    deliveries.append(advice)
