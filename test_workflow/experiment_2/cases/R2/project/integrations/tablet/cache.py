"""Lantern display 4.0, local replica used by the park-and-resume firmware."""
from dataclasses import dataclass, field


@dataclass
class View:
    room: str
    start: str
    end: str
    watermark: int = 0
    pending: str | None = None
    cards: dict = field(default_factory=dict)

    def snapshot(self, connection):
        response = connection.get("/ops/calendar/", {
            "start": self.start, "end": self.end, "room": self.room,
        })
        if response.status_code != 200:
            raise ValueError("Initial room download failed")
        snapshot = response.json()
        self.cards = {card["key"]: card for card in snapshot["rows"]}
        self.watermark = snapshot["revision"]
        self.pending = None

    def request(self, limit):
        params = {"start": self.start, "end": self.end, "limit": limit}
        if self.pending is None:
            params["after"] = self.watermark
        else:
            params["next"] = self.pending
        return params

    def refresh(self, connection, limit=20):
        response = connection.get(f"/boards/{self.room}/", self.request(limit))
        if response.status_code == 400:
            if response.json()["error"] == "cursor":
                raise ValueError("Mismatched parked view")
            raise ValueError("Invalid interval")
        if response.status_code != 200:
            return False
        data = response.json()
        if data["next"] is not None:
            if len(data["events"]) != limit or data["watermark"] != self.watermark:
                raise ValueError("Incomplete display page")
        replacement = self.cards.copy()
        for event in data["events"]:
            if event["revision"] <= self.watermark:
                raise ValueError("Historical edit already checkpointed")
            if event["row"] is None:
                replacement.pop(event["key"], None)
            else:
                if event["row"]["room"] != self.room or event["row"]["key"] != event["key"]:
                    raise ValueError("Incorrect display")
                replacement[event["key"]] = event["row"]
        self.cards = replacement
        self.pending = data["next"]
        self.watermark = data["watermark"]
        return self.pending is None
