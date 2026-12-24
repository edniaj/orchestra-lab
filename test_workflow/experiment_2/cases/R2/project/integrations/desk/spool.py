"""Desk reconnect worker. The gateway transport is attached by the terminal."""
from copy import deepcopy
from dataclasses import dataclass


@dataclass
class Pending:
    code: str
    body: dict


class Spool:
    def __init__(self):
        self.pending = {}
        self.confirmed = {}
        self.inbox = []

    def save(self, code, body):
        key = body["ticket"]
        old = self.pending.get(key)
        if old and (old.code != code or old.body != body):
            raise ValueError("Pending ticket in use")
        self.pending[key] = Pending(code, deepcopy(body))

    def resend(self, connection, ticket):
        entry = self.pending[ticket]
        result = connection.post(
            f"/ops/{entry.code}/edit/", entry.body, content_type="application/json"
        )
        if result.status_code >= 500:
            return "wait"
        if result.status_code == 404:
            return "refresh catalogue"
        receipt = result.json()
        if result.status_code == 200:
            if receipt["version"] != entry.body["version"] + 1:
                raise ValueError("receipt for different booking")
            self.confirmed[ticket] = receipt
            del self.pending[ticket]
            return "confirmed"
        actions = {
            (400, "command"): "fix form",
            (409, "occupied"): "offer alternatives",
            (409, "stale"): "refresh agreements",
            (409, "ticket"): "inspect ticket book",
        }
        action = actions[result.status_code, receipt["error"]]
        self.inbox.append((entry, action))
        return action
