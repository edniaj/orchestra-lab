"""Exercise both Django server adapters with deterministic in-process clients."""

import asyncio
import hashlib
import json
import tracemalloc
from time import perf_counter

from django.core.asgi import get_asgi_application
from django.core.wsgi import get_wsgi_application
from django.test import RequestFactory, SimpleTestCase, override_settings

from pilotapp.feed import Feed, FeedError


EXPORT = "/exports/orders.csv"
HEADER = b"order,label\r\n"


def expected(feed):
    digest = hashlib.sha256(HEADER)
    for number in range(feed.size * feed.batches):
        line = f'{number},"Café, ""north""\n{"x" * feed.width}{number}"\r\n'
        digest.update(line.encode("utf-8"))
    return digest.digest()


class Sink:
    def __init__(self, feed):
        self.feed = feed
        self.status = None
        self.headers = {}
        self.digest = hashlib.sha256()
        self.length = 0
        self.first_data_batch = None
        self.start = perf_counter()
        self.first_body_ms = None
        self.done = False

    def accept(self, data):
        if data and self.first_body_ms is None:
            self.first_body_ms = (perf_counter() - self.start) * 1000
        self.digest.update(data)
        self.length += len(data)
        if self.first_data_batch is None and self.length > len(HEADER):
            self.first_data_batch = self.feed.batches_read


def wsgi_request(feed, stop=None, path=EXPORT):
    sink = Sink(feed)

    def start_response(status, headers):
        sink.status = int(status.split()[0])
        sink.headers = {key.lower(): value for key, value in headers}

    with override_settings(ORDER_FEED=feed):
        env = RequestFactory().get(path).environ
        response = get_wsgi_application()(env, start_response)
        try:
            if stop != "headers":
                for chunk in response:
                    sink.accept(chunk)
                    if stop == "body" and sink.first_data_batch is not None:
                        break
                else:
                    sink.done = True
        finally:
            # A WSGI server closes the iterable even on early termination.
            response.close()
    return sink


async def asgi_request(feed, stop=None, path=EXPORT):
    sink = Sink(feed)
    disconnect = asyncio.Event()
    blocked = asyncio.Event()
    request_pending = True

    async def receive():
        nonlocal request_pending
        if request_pending:
            request_pending = False
            return {"type": "http.request", "body": b"", "more_body": False}
        await disconnect.wait()
        return {"type": "http.disconnect"}

    async def send(message):
        if message["type"] == "http.response.start":
            sink.status = message["status"]
            sink.headers = {
                k.decode("latin1").lower(): v.decode("latin1")
                for k, v in message["headers"]
            }
            if stop == "headers":
                disconnect.set()
                await blocked.wait()
        else:
            sink.accept(message.get("body", b""))
            if stop == "body" and sink.first_data_batch is not None:
                disconnect.set()
                await blocked.wait()
            if not message.get("more_body", False):
                sink.done = True

    async def wait_for_data(index):
        if index == 1:
            disconnect.set()
            await blocked.wait()

    scope = {
        "type": "http", "http_version": "1.1", "method": "GET",
        "scheme": "http", "path": path, "raw_path": path.encode(),
        "query_string": b"", "headers": [(b"host", b"testserver")],
        "server": ("testserver", 80), "client": ("127.0.0.1", 1234),
    }
    previous = feed.before_async_batch
    if stop == "reading":
        feed.before_async_batch = wait_for_data
    try:
        with override_settings(ORDER_FEED=feed):
            app = get_asgi_application()
            await asyncio.wait_for(app(scope, receive, send), timeout=15)
            if stop and not disconnect.is_set():
                raise AssertionError("The requested interruption point was never reached")
    finally:
        feed.before_async_batch = previous
    return sink


class ExportContract(SimpleTestCase):
    def assert_released(self, feed):
        self.assertEqual(feed.active, set())
        self.assertCountEqual(feed.releases, range(1, feed.opened + 1))

    def assert_csv(self, sink, feed):
        self.assertEqual(sink.status, 200)
        self.assertTrue(sink.done)
        self.assertEqual(sink.headers["content-type"].lower(), "text/csv; charset=utf-8")
        self.assertEqual(
            sink.headers["content-disposition"], 'attachment; filename="orders.csv"'
        )
        self.assertEqual(sink.digest.digest(), expected(feed))
        self.assertGreater(feed.opened, 0)
        self.assert_released(feed)

    def test_wsgi_abandon_and_reuse(self):
        feed = Feed(capacity=2)
        held = feed.open()
        try:
            for point in ["headers", "body"] * 4:
                sink = wsgi_request(feed, point)
                self.assertEqual(sink.status, 200)
                self.assertFalse(sink.done)
                if point == "body":
                    self.assertIsNotNone(sink.first_data_batch)
                self.assertEqual(feed.active, {held.ticket})
                self.assertCountEqual(feed.releases, range(2, feed.opened + 1))
        finally:
            held.close()
        self.assert_csv(wsgi_request(feed), feed)

    async def test_asgi_abandon_and_reuse(self):
        feed = Feed(capacity=2)
        held = feed.open()
        try:
            for point in ["headers", "body", "reading"] * 3:
                sink = await asgi_request(feed, point)
                self.assertEqual(sink.status, 200)
                self.assertFalse(sink.done)
                self.assertEqual(feed.active, {held.ticket})
                self.assertCountEqual(feed.releases, range(2, feed.opened + 1))
        finally:
            held.close()
        self.assert_csv(await asgi_request(feed), feed)

    def test_wsgi_fault_and_recovery(self):
        feed = Feed(capacity=1, fault_at=2)
        with self.assertRaises(FeedError):
            wsgi_request(feed)
        self.assert_released(feed)
        feed.fault_at = None
        self.assert_csv(wsgi_request(feed), feed)

    async def test_asgi_fault_and_recovery(self):
        feed = Feed(capacity=1, fault_at=2)
        with self.assertRaises(FeedError):
            await asgi_request(feed)
        self.assert_released(feed)
        feed.fault_at = None
        self.assert_csv(await asgi_request(feed), feed)

    def test_sync_streaming(self):
        self.measure("WSGI", wsgi_request)

    def test_async_streaming(self):
        self.measure("ASGI", lambda feed: asyncio.run(asgi_request(feed)))

    def measure(self, protocol, request):
        # Warm Django imports and check the zero-row case before tracing.
        small = Feed(batches=0)
        self.assert_csv(request(small), small)
        feed = Feed(batches=96, size=16, width=8192)
        owns_trace = not tracemalloc.is_tracing()
        if owns_trace:
            tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            tracemalloc.reset_peak()
            sink = request(feed)
            peak = tracemalloc.get_traced_memory()[1] - before
        finally:
            if owns_trace:
                tracemalloc.stop()
        print("METRIC " + json.dumps({
            "name": "streaming", "protocol": protocol,
            "body_bytes": sink.length, "peak_python_bytes": peak,
            "first_body_ms": sink.first_body_ms,
            "batches_at_first_row": sink.first_data_batch,
        }))
        self.assert_csv(sink, feed)
        self.assertIsNotNone(sink.first_data_batch)
        self.assertLess(sink.first_data_batch, feed.batches)
        self.assertLess(peak, 6 * 1024 * 1024)

    def test_health_and_capacity(self):
        feed = Feed(capacity=0)
        for path, status, body in [("/health/", 200, b"ready"), (EXPORT, 503, b"busy")]:
            for sink in [wsgi_request(feed, path=path), asyncio.run(asgi_request(feed, path=path))]:
                self.assertEqual(sink.status, status)
                self.assertTrue(sink.done)
                self.assertEqual(sink.digest.digest(), hashlib.sha256(body).digest())
        self.assertEqual(feed.opened, 0)
