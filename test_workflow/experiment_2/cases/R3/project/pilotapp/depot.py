"""Local transport double for the studio's object depot."""
from copy import deepcopy

attempts = []
stored = {}
outages = set()
lost_acks = set()


class Offline(Exception):
    pass


def put(key, payload):
    """Install an immutable object. The launch index makes the reel visible."""
    attempts.append(key)
    if key in outages:
        raise Offline("no route")
    if key in stored and stored[key] != payload:
        raise ValueError("immutable object changed")
    stored[key] = deepcopy(payload)
    if key in lost_acks:
        lost_acks.remove(key)
        raise Offline("commit reply lost")


def reset():
    attempts.clear()
    stored.clear()
    outages.clear()
    lost_acks.clear()
