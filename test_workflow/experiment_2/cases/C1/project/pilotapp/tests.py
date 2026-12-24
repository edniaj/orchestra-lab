"""Published smoke checks for checkout, the handheld API and journal import."""

import json
from datetime import date
from pathlib import Path

from django.test import TransactionTestCase

from . import archive, batch, billing, checkout, courier, statements
from .checkout import BasketLine, reserve
from .models import Bin, Document, Hold, Movement, Order, Shop


class CounterService(TransactionTestCase):
    def setUp(self):
        courier.deliveries.clear()
        self.addCleanup(courier.deliveries.clear)
        self.shop = Shop.objects.create(code="strand", zone="Europe/Dublin")
        self.bin = Bin.objects.create(
            shop=self.shop, sku="INK", depot="Salthill", priority=10, on_hand=8
        )
        self.order = reserve(
            "strand", "AA-1", [BasketLine("L", "INK", 3, 935, 91)], freight=150
        )
        self.url = "/ops/strand/AA-1/"
        self.body = {
            "id": "desk-07", "seq": 1, "op": "ship",
            "at": "2026-12-22T08:15:00Z", "lines": [{"line": "L", "qty": 3}],
        }

    def post(self, body):
        return self.client.post(self.url + "events/", body, content_type="application/json")

    def test_reservations_reduce_availability(self):
        self.bin.refresh_from_db()
        self.assertEqual((self.bin.held, self.bin.free), (3, 5))
        self.assertEqual(Hold.objects.get().remaining, 3)
        self.assertEqual(self.client.get(self.url).json(), {
            "order": "AA-1", "cursor": 0, "state": "reserved",
            "lines": [{"line": "L", "open": 3, "sent": 0, "void": 0, "back": 0}],
            "due": 0, "currency": "EUR",
        })

    def test_empty_bin_rollback(self):
        with self.assertRaises(checkout.NoStock):
            reserve("strand", "AA-2", [
                BasketLine("L", "INK", 2, 700, 10),
                BasketLine("Z", "MISSING", 1, 0, 0),
            ])
        self.bin.refresh_from_db()
        self.assertEqual(self.bin.held, 3)
        self.assertFalse(Order.objects.filter(code="AA-2").exists())

    def test_single_dispatch(self):
        result = self.post(self.body)
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json(), {"status": "applied", "cursor": 1, "dropped": []})
        self.bin.refresh_from_db()
        self.assertEqual((self.bin.on_hand, self.bin.held), (5, 0))
        self.assertEqual((Movement.objects.get().start, Movement.objects.get().units), (0, 3))
        self.assertEqual(self.client.get(self.url).json()["state"], "fulfilled")
        self.assertEqual(self.client.get(self.url).json()["due"], 1085)
        self.assertEqual(courier.deliveries, [
            courier.Advice("strand", "AA-1", "desk-07", "EUR", 935, 91, 150)
        ])
        self.assertTrue(Document.objects.get().sent)
        self.assertEqual(billing.retry("strand"), 0)

    def test_message_repeated_by_night_shift(self):
        self.post(self.body)
        results = list(batch.forward("strand", [
            json.dumps({"ref": "AA-1", "payload": self.body})
        ]))
        self.assertEqual(results, [(200, {"status": "duplicate", "cursor": 1, "dropped": []})])
        self.assertEqual(Document.objects.count(), 1)
        self.assertEqual(len(courier.deliveries), 1)

    def test_void_at_till(self):
        result = self.post({**self.body, "op": "cancel"})
        self.assertEqual(result.status_code, 201)
        self.bin.refresh_from_db()
        self.assertEqual((self.bin.free, self.bin.on_hand), (8, 8))
        self.assertEqual(self.client.get(self.url).json()["state"], "cancelled")
        self.assertEqual(courier.deliveries, [])

    def test_reject_ambiguous_counts(self):
        for qty in ("3", 2.5, 0, -1, True, None):
            body = {**self.body, "lines": [{"line": "L", "qty": qty}]}
            self.assertEqual(self.post(body).status_code, 400)
        self.assertFalse(self.order.packets.exists())

    def test_methods_and_namespace(self):
        self.assertEqual(self.client.get(self.url + "events/").status_code, 405)
        self.assertEqual(self.client.post(self.url).status_code, 405)
        self.assertEqual(self.client.get("/ops/cliffs/AA-1/").status_code, 404)
        self.assertEqual(self.client.get("/finance/strand/jan.csv").status_code, 400)

    def test_daybook_download_without_sales(self):
        result = self.client.get("/finance/strand/2026-12-22.csv")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result["Content-Type"], "text/csv; charset=utf-8")
        self.assertEqual(result["Content-Disposition"], 'attachment; filename="strand-2026-12-22.csv"')
        self.assertEqual(result.content, (",".join(statements.HEADER) + "\r\n").encode())


class TransferTests(TransactionTestCase):
    def test_import_keeps_historical_moves_without_replaying_stock_or_till(self):
        source = Path(__file__).parent / "fixtures" / "lighthouse.json"
        order = archive.install(json.loads(source.read_text(encoding="utf-8")))
        self.assertEqual(order.cursor, 6)
        self.assertEqual(order.packets.filter(applied=True).count(), 6)
        self.assertEqual(Movement.objects.filter(origin__isnull=False).count(), 4)
        self.assertEqual(Hold.objects.get(rank=0).bin.quarantine, 1)
        self.assertFalse(Document.objects.exists())
        self.assertEqual(
            statements.render(order.shop, date(2026, 10, 25)),
            (",".join(statements.HEADER) + "\r\n").encode(),
        )
