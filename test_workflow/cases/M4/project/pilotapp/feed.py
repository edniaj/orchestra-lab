"""Simulated cursor service. Tests can supply different feeds through settings."""

import asyncio
from threading import Lock


class FeedBusy(Exception):
    pass


class FeedError(Exception):
    pass


class Feed:
    def __init__(self, *, batches=6, size=4, width=16, capacity=2, fault_at=None):
        self.batches = batches
        self.size = size
        self.width = width
        self.capacity = capacity
        self.fault_at = fault_at
        self.opened = 0
        self.releases = []
        self.active = set()
        self.batches_read = 0
        self._lock = Lock()
        self.before_async_batch = None

    def open(self):
        with self._lock:
            if len(self.active) >= self.capacity:
                raise FeedBusy
            self.opened += 1
            self.active.add(self.opened)
            return Cursor(self, self.opened)


class Cursor:
    def __init__(self, feed, ticket):
        self.feed = feed
        self.ticket = ticket
        self.closed = False
        self.index = 0

    def fetch(self):
        if self.closed:
            raise FeedError("Cursor already closed")
        if self.index == self.feed.fault_at:
            raise FeedError("Order service interrupted")
        if self.index >= self.feed.batches:
            return []
        start = self.index * self.feed.size
        self.index += 1
        self.feed.batches_read += 1
        return [
            (number, 'Café, "north"\n' + "x" * self.feed.width + str(number))
            for number in range(start, start + self.feed.size)
        ]

    async def afetch(self):
        await asyncio.sleep(0)
        if self.feed.before_async_batch is not None:
            await self.feed.before_async_batch(self.index)
        return self.fetch()

    def close(self):
        with self.feed._lock:
            self.feed.releases.append(self.ticket)
            self.feed.active.discard(self.ticket)
            self.closed = True


default_feed = Feed()
