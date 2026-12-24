"""Boundary doubles for the operator gateway and the room broker.

The fixture client supplies the trusted upstream identity headers. Production
overwrites those headers at ingress. All calls stay local.
"""
from dataclasses import dataclass

from django.core import signing
from django.http import Http404

from .models import Network


def caller(request):
    device = request.headers.get("X-Device")
    network = request.headers.get("X-Network")
    if not device or not network:
        raise Http404
    try:
        return Network.objects.get(slug=network), device
    except Network.DoesNotExist:
        raise Http404 from None


def encode(scope, after, high, last):
    return signing.dumps([scope, after, high, last], salt="rooms/p2")


def decode(token, scope):
    try:
        bound, after, high, last = signing.loads(token, salt="rooms/p2")
    except signing.BadSignature as exc:
        raise ValueError("cursor") from exc
    if scope != bound:
        raise ValueError("cursor")
    return after, high, last


@dataclass(frozen=True)
class Alert:
    network: str
    room: str
    revision: int
    drops: tuple[str, ...]
    refresh: tuple[str, ...]


class BrokerOffline(Exception):
    pass


offline = set()
published = []


def publish(alert):
    if (alert.network, alert.room) in offline:
        raise BrokerOffline(alert.room)
    published.append(alert)
