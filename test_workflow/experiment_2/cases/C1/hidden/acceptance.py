"""Independent operational checks for the four cumulative owner requests."""

import json
from datetime import date
from itertools import permutations
from pathlib import Path
from unittest.mock import patch

from django.db import IntegrityError, connection, transaction
from django.test import TransactionTestCase
from django.test.utils import CaptureQueriesContext

import pilotapp
from pilotapp import archive, batch, billing, courier, intake, repair, statements
from pilotapp.checkout import BasketLine, reserve
from pilotapp.models import Bin, Document, Hold, Line, Movement, Order, Packet, Shop


def handheld(seq, qty, *, op="ship", key=None, when="2026-11-15T12:00:00Z",
             code="A", source=None, reason="restock"):
    body = {
        "id": key or f"m{seq}", "op": op, "seq": seq, "at": when,
        "lines": [{"line": code, "qty": qty}],
    }
    if source is not None:
        body.update(source=source, reason=reason)
    return body


def relay(seq, rows, *, kind="despatched", key=None,
          when="2026-11-15T13:00:00+01:00", **extra):
    return {
        "v": 2, "message": key or f"m{seq}", "kind": kind, "revision": seq,
        "occurred": when, "items": [{"ref": code, "units": n} for code, n in rows],
        **extra,
    }


def ack(cursor, status="applied", dropped=()):
    return {"cursor": cursor, "status": status, "dropped": list(dropped)}


def rows(*tables):
    return {
        table.__name__: list(table.objects.order_by("pk").values())
        for table in tables
    }


def physical():
    return rows(Order, Line, Bin, Hold, Packet, Movement)


def spans(order):
    return list(
        Movement.objects.filter(packet__order=order)
        .order_by("packet__seq", "hold__line__code", "start")
        .values_list(
            "packet__seq", "hold__line__code", "hold__bin__depot",
            "start", "units", "origin__packet__seq",
        )
    )


def bills(order):
    return list(
        Document.objects.filter(packet__order=order).order_by("packet__seq")
        .values_list("packet__seq", "goods", "tax", "freight")
    )


def lighthouse():
    journal = Path(pilotapp.__file__).parent / "fixtures" / "lighthouse.json"
    return archive.install(json.loads(journal.read_text(encoding="utf-8")))


class Desk(TransactionTestCase):
    def setUp(self):
        courier.deliveries.clear()
        self.addCleanup(courier.deliveries.clear)
        self.shop = Shop.objects.create(code="port", zone="Europe/Dublin")
        self.first = self.bin("F", 2, 5)
        self.empty = self.bin("S", 0, 6)
        self.last = self.bin("L", 20, 7)
        self.order = reserve(
            "port", "P", [BasketLine("A", "mask", 5, 1003, 117)], freight=225
        )
        self.neighbour = reserve(
            "port", "N", [BasketLine("A", "mask", 4, 601, 16)], freight=10
        )
        self.url = "/ops/port/P/"

    def bin(self, depot, stock, priority):
        return Bin.objects.create(
            shop=self.shop, sku="mask", depot=depot, priority=priority, on_hand=stock
        )

    def post(self, body):
        response = self.client.post(self.url + "events/", body, content_type="application/json")
        return response.status_code, response.json()

    def ok(self, body, cursor=None, dropped=()):
        seq = body.get("seq", body.get("revision"))
        self.assertEqual(self.post(body), (201, ack(cursor or seq, dropped=dropped)))

    def status(self):
        return self.client.get(self.url).json()

    def stock(self):
        return list(
            Bin.objects.filter(shop=self.shop).order_by("depot")
            .values_list("depot", "on_hand", "held", "quarantine")
        )

    def holds(self):
        return list(
            Hold.objects.filter(line__order=self.order).order_by("line__code", "rank")
            .values_list("line__code", "rank", "dispatched", "cancelled", "returned")
        )


class Stage1Packing(Desk):
    def test_split_uses_checkout_rank_through_rota_change(self):
        Bin.objects.filter(pk=self.last.pk).update(priority=1)
        self.ok(handheld(1, 4))
        self.assertEqual(spans(self.order), [
            (1, "A", "F", 0, 2, None), (1, "A", "L", 2, 2, None),
        ])
        self.assertEqual(self.holds(), [("A", 0, 2, 0, 0), ("A", 2, 2, 0, 0)])
        self.assertEqual(self.stock(), [("F", 0, 0, 0), ("L", 18, 5, 0), ("S", 0, 0, 0)])
        self.assertEqual(self.status()["state"], "partial")
        self.assertEqual(self.status()["lines"], [
            {"line": "A", "open": 1, "sent": 4, "void": 0, "back": 0}
        ])

    def test_release_tail_leaves_reserved_head(self):
        self.ok(handheld(1, 4, op="cancel"))
        self.assertEqual(self.status()["state"], "reserved")
        self.ok(handheld(2, 1))
        self.assertEqual(spans(self.order), [
            (1, "A", "F", 1, 1, None), (1, "A", "L", 2, 3, None),
            (2, "A", "F", 0, 1, None),
        ])
        self.assertEqual(self.stock(), [("F", 1, 0, 0), ("L", 20, 4, 0), ("S", 0, 0, 0)])
        self.assertEqual(self.status()["state"], "fulfilled")
        self.assertEqual(self.neighbour.lines.get().open_units, 4)

    def test_cancelling_one_after_dispatch_cannot_consume_next_pick(self):
        self.ok(handheld(1, 1))
        self.ok(handheld(2, 1, op="cancel"))
        self.assertEqual(self.holds(), [("A", 0, 1, 0, 0), ("A", 2, 0, 1, 0)])
        self.ok(handheld(3, 3))
        self.assertEqual(spans(self.order)[-2:], [
            (3, "A", "F", 1, 1, None), (3, "A", "L", 2, 2, None)
        ])
        self.assertEqual(self.status()["lines"][0]["void"], 1)

    def test_rejection_restores_all_lines_and_releases_claim(self):
        other = reserve("port", "J", [
            BasketLine("a", "mask", 2, 10, 1), BasketLine("b", "mask", 1, 3, 1),
        ])
        before = physical()
        payload = handheld(1, 2, code="a")
        payload["lines"].append({"line": "b", "qty": 2})
        self.assertEqual(intake.receive("port", "J", payload), (409, {"error": "quantity"}))
        self.assertEqual(physical(), before)
        self.assertFalse(Document.objects.exists())
        self.assertEqual(courier.deliveries, [])
        payload["lines"][1]["qty"] = 1
        self.assertEqual(intake.receive("port", "J", payload), (201, ack(1)))
        self.assertEqual(spans(other), [
            (1, "a", "L", 0, 2, None), (1, "b", "L", 0, 1, None),
        ])
        self.assertEqual(self.stock()[1], ("L", 17, 7, 0))

    def test_unknown_line_cannot_poison_night_forwarder(self):
        bad = handheld(1, 1, code="a")
        good = handheld(1, 1)
        output = list(batch.forward("port", [
            json.dumps({"ref": "P", "payload": body}) for body in (bad, good)
        ]))
        self.assertEqual(output, [(409, {"error": "line"}), (201, ack(1))])
        self.assertEqual(spans(self.order), [(1, "A", "F", 0, 1, None)])

    def test_same_sku_promotions_stay_separate_in_one_bin(self):
        sale = reserve("port", "J", [
            BasketLine("a", "mask", 3, 100, 5), BasketLine("b", "mask", 2, 0, 0)
        ])
        payload = handheld(1, 1, code="b")
        payload["lines"].append({"line": "a", "qty": 2})
        self.assertEqual(intake.receive("port", "J", payload), (201, ack(1)))
        self.assertEqual(self.stock()[1], ("L", 17, 9, 0))
        self.assertEqual([line.open_units for line in sale.lines.order_by("code")], [1, 1])
        self.assertEqual(self.order.lines.get().open_units, 5)


class Stage2Bridge(Desk):
    def test_bridge_consolidates_rows_and_replays_across_protocols(self):
        sale = reserve("port", "J", [
            BasketLine("z", "mask", 3, 101, 17), BasketLine("B", "mask", 2, 90, 2),
        ])
        body = relay(1, [("z", 1), ("B", 1), ("z", 1)], trace="trip-4")
        output = list(batch.forward("port", [json.dumps({"ref": "J", "payload": body})]))
        self.assertEqual(output, [(201, ack(1))])
        expected = handheld(1, 1, code="B", when="2026-11-15T12:00:00+00:00")
        expected["lines"].append({"line": "z", "qty": 2})
        self.assertEqual(sale.packets.get().body, expected)
        expected["lines"].reverse()
        self.assertEqual(
            intake.receive("port", "J", {**expected, "v": 1, "trace": "recovered"}),
            (200, ack(1, "duplicate")),
        )
        self.assertEqual(len(courier.deliveries), 1)

    def test_claims_version_types_and_fields_are_validated_before_storage(self):
        v1 = handheld(1, 1)
        v2 = relay(1, [("A", 1)])
        bad = [
            {**v1, "v": True}, {**v1, "v": 1.0}, {**v1, "v": 3},
            {**v1, "trace": 4}, {**v1, "lines": v1["lines"] * 2},
            {**v1, "source": "x"}, {**v1, "at": "2026-11-15T01:15:00"},
            {**v2, "revision": True}, {**v2, "kind": "ship"}, {**v2, "message": "0" * 51},
            {**v2, "id": "m1"}, {**v2, "items": [{"ref": "A", "units": 1, "extra": 1}]},
            {**v2, "items": []}, {**v2, "items": [None]}, relay(3, [("A", 1_000_000), ("A", 1)]),
        ]
        for payload in bad:
            self.assertEqual(self.post(payload), (400, {"error": "invalid"}), payload)
        self.assertEqual(self.post(relay(3, [("OUTSIDE", 1)])), (409, {"error": "line"}))
        self.assertFalse(Packet.objects.exists())

    def test_future_claims_reserve_both_keys_without_touching_physical_state(self):
        before = rows(Order, Line, Bin, Hold, Movement, Document)
        self.assertEqual(self.post(handheld(3, 1)), (202, ack(0, "waiting")))
        self.assertEqual(self.post(relay(3, [("A", 1)])), (200, ack(0, "duplicate")))
        self.assertEqual(self.post(handheld(3, 2)), (409, {"error": "conflict"}))
        self.assertEqual(self.post(handheld(3, 1, key="alt")), (409, {"error": "sequence"}))
        self.assertEqual(self.post(handheld(1, 1, key="m3")), (409, {"error": "conflict"}))
        self.assertEqual(rows(Order, Line, Bin, Hold, Movement, Document), before)
        self.assertFalse(Packet.objects.get().applied)
        self.assertEqual(courier.deliveries, [])
        self.assertEqual(self.status()["cursor"], 0)

    def test_missing_revision_drains_only_good_prefix_and_reopens_bad_slot(self):
        bad = handheld(3, 4)
        last = relay(4, [("A", 1)], kind="released")
        for payload in (last, bad, handheld(2, 1)):
            self.assertEqual(self.post(payload), (202, ack(0, "waiting")))
        self.ok(handheld(1, 2), cursor=2, dropped=["m3"])
        self.assertEqual(list(self.order.packets.order_by("seq").values_list("seq", "applied")),
                         [(1, True), (2, True), (4, False)])
        self.assertEqual(self.status()["lines"][0]["open"], 2)
        self.ok(handheld(3, 1), cursor=4)
        self.assertEqual([item.event for item in courier.deliveries], ["m1", "m2", "m3"])
        self.assertEqual(self.status()["state"], "fulfilled")

    def test_rejected_waiting_multiline_undoes_its_early_lines(self):
        sale = reserve("port", "J", [
            BasketLine("a", "mask", 3, 100, 10), BasketLine("b", "mask", 1, 5, 1),
        ])
        bad = relay(2, [("a", 2), ("b", 2)])
        self.assertEqual(intake.receive("port", "J", bad), (202, ack(0, "waiting")))
        self.assertEqual(intake.receive("port", "J", handheld(1, 1, code="a")),
                         (201, ack(1, dropped=["m2"])))
        self.assertEqual(spans(sale), [(1, "a", "L", 0, 1, None)])
        self.assertEqual(sale.lines.get(code="a").open_units, 2)
        self.assertEqual(intake.receive("port", "J", handheld(2, 1, code="b", key="new")),
                         (201, ack(2)))

    def test_replay_identity_is_scoped_and_conflict_precedes_collision(self):
        second = Shop.objects.create(code="inland", zone="UTC")
        Bin.objects.create(shop=second, sku="mask", depot="A", priority=1, on_hand=3)
        reserve(second.code, "P", [BasketLine("A", "mask", 3, 81, 1)])
        for pair in (("port", "P"), ("port", "N"), ("inland", "P")):
            self.assertEqual(intake.receive(*pair, handheld(1, 1)), (201, ack(1)))
        self.ok(handheld(2, 1))
        self.assertEqual(self.post(handheld(2, 1, key="m1")), (409, {"error": "conflict"}))
        self.assertEqual(self.post(handheld(1, 1, when="2026-11-15T12:00:00.1Z")),
                         (409, {"error": "conflict"}))
        self.assertEqual(self.post(handheld(1, 1)), (200, ack(2, "duplicate")))
        self.assertEqual(len(courier.deliveries), 4)

    def test_system_failure_restores_old_waiting_suffix_and_suppresses_mail(self):
        self.assertEqual(self.post(handheld(2, 1)), (202, ack(0, "waiting")))
        before = physical()
        table = connection.ops.quote_name(Movement._meta.db_table)
        trigger = f"""
            CREATE TRIGGER fail_second_move BEFORE INSERT ON {table}
            WHEN EXISTS (SELECT 1 FROM {table})
            BEGIN SELECT RAISE(ABORT, 'scanner storage fault'); END
        """
        with connection.cursor() as db:
            db.execute(trigger)
        try:
            with self.assertRaises(IntegrityError):
                intake.receive("port", "P", handheld(1, 1))
        finally:
            with connection.cursor() as db:
                db.execute("DROP TRIGGER fail_second_move")
        self.assertEqual(physical(), before)
        self.assertFalse(Document.objects.exists())
        self.assertEqual(courier.deliveries, [])
        self.ok(handheld(1, 1), cursor=2)

    def test_all_four_stop_orders_converge_despite_capture_clock(self):
        for index, ordering in enumerate(permutations((1, 2, 3, 4))):
            code = f"x{index}"
            Bin.objects.create(shop=self.shop, sku=code, depot="J", priority=1, on_hand=4)
            sale = reserve("port", code, [BasketLine("a", code, 4, 41, 7)], freight=3)
            seen, cursor = set(), 0
            for seq in ordering:
                seen.add(seq)
                expected = 201 if seq == cursor + 1 else 202
                while cursor + 1 in seen:
                    cursor += 1
                scan = handheld(seq, 1, code="a", when=f"2026-11-01T00:00:0{5-seq}Z")
                status = "applied" if expected == 201 else "waiting"
                self.assertEqual(intake.receive("port", code, scan), (expected, ack(cursor, status)))
            self.assertEqual(bills(sale), [(1, 10, 1, 3), (2, 10, 2, 0),
                                          (3, 10, 2, 0), (4, 11, 2, 0)])


class Stage3Credits(Desk):
    def test_split_pennies_and_carriage_follow_ordinals_not_each_dispatch(self):
        self.ok(handheld(1, 2))
        self.ok(handheld(2, 1))
        self.ok(handheld(3, 1, op="cancel"))
        self.ok(handheld(4, 1))
        self.assertEqual(bills(self.order), [
            (1, 401, 46, 225), (2, 200, 24, 0), (4, 201, 23, 0)
        ])
        self.assertEqual(self.status()["due"], 1027)
        self.assertEqual(courier.deliveries[-1], courier.Advice("port", "P", "m4", "EUR", 201, 23, 0))

    def test_source_peel_crosses_bins_without_invading_next_shipment(self):
        self.ok(handheld(1, 3))
        self.ok(handheld(2, 1))
        self.ok(relay(3, [("A", 1), ("A", 1)], kind="received", shipment="m1", quality="A"))
        self.ok(handheld(4, 1, op="return", source="m1", reason="quarantine"))
        self.assertEqual(spans(self.order)[-3:], [
            (3, "A", "F", 1, 1, 1), (3, "A", "L", 2, 1, 1), (4, "A", "F", 0, 1, 1),
        ])
        for move in Movement.objects.filter(origin__isnull=False):
            self.assertEqual(move.hold_id, move.origin.hold_id)
        self.assertEqual(self.holds(), [("A", 0, 2, 0, 2), ("A", 2, 2, 0, 1)])
        self.assertEqual(self.stock(), [("F", 1, 0, 1), ("L", 19, 5, 0), ("S", 0, 0, 0)])
        self.assertEqual(bills(self.order), [
            (1, 601, 70, 225), (2, 201, 23, 0), (3, -401, -47, 0), (4, -200, -23, 0)
        ])
        self.assertEqual(self.status()["state"], "partial")
        self.assertEqual(self.status()["due"], 426)
        before = physical()
        self.assertEqual(self.post(handheld(5, 1, op="return", source="m1")),
                         (409, {"error": "quantity"}))
        self.assertEqual(physical(), before)
        self.ok(handheld(5, 1, op="return", source="m2"))
        self.ok(handheld(6, 1, op="cancel"))
        self.assertEqual(self.status()["state"], "returned")
        self.assertEqual(self.status()["due"], 225)
        self.assertEqual(len(courier.deliveries), 5)

    def test_no_roundoff_on_large_values_and_zero_cost_receipts(self):
        total = 9_007_199_254_740_999
        order = reserve("port", "Z", [
            BasketLine("i", "mask", 3, total, 19), BasketLine("j", "mask", 1, 0, 0),
        ], currency="GBP")
        for seq, code, qty in ((1, "i", 1), (2, "i", 2), (3, "j", 1)):
            self.assertEqual(intake.receive("port", "Z", handheld(seq, qty, code=code)), (201, ack(seq)))
        receipt = handheld(4, 1, code="j", op="return", source="m3")
        self.assertEqual(intake.receive("port", "Z", receipt), (201, ack(4)))
        self.assertEqual(bills(order), [
            (1, 3_002_399_751_580_333, 6, 0), (2, 6_004_799_503_160_666, 13, 0),
            (3, 0, 0, 0), (4, 0, 0, 0),
        ])
        self.assertEqual(courier.deliveries[-1].currency, "GBP")

    def test_cross_order_cancel_and_future_sources_are_not_receivable(self):
        self.assertEqual(intake.receive("port", "N", handheld(1, 1, key="near")), (201, ack(1)))
        self.ok(handheld(1, 1, op="cancel"))
        self.assertEqual(self.post(handheld(3, 2)), (202, ack(1, "waiting")))
        for source in ("near", "m1", "m3", "missing"):
            self.assertEqual(self.post(handheld(2, 1, op="return", source=source)),
                             (409, {"error": "source"}))
        self.ok(handheld(2, 1), cursor=3)
        other = reserve("port", "Q", [
            BasketLine("L", "mask", 1, 70, 3), BasketLine("M", "mask", 1, 70, 3),
        ])
        self.assertEqual(intake.receive("port", other.code, handheld(1, 1, code="M")), (201, ack(1)))
        invalid = handheld(2, 1, code="L", op="return", source="m1")
        self.assertEqual(intake.receive("port", other.code, invalid), (409, {"error": "quantity"}))

    def test_receipt_precedes_shipment_and_replays_across_routing_change(self):
        delivery = relay(2, [("A", 1)], kind="received", shipment="m1", quality="B")
        self.assertEqual(self.post(delivery), (202, ack(0, "waiting")))
        self.ok(handheld(1, 2), cursor=2)
        same = handheld(2, 1, op="return", source="m1", reason="quarantine")
        self.assertEqual(self.post(same), (200, ack(2, "duplicate")))
        self.assertEqual(self.post({**delivery, "quality": "A"}), (409, {"error": "conflict"}))
        self.assertEqual(self.post({**delivery, "shipment": "another"}), (409, {"error": "conflict"}))
        self.assertEqual(self.post({**delivery, "quality": "reject"}), (400, {"error": "invalid"}))
        self.assertEqual(self.post(handheld(3, 1, op="return")), (400, {"error": "invalid"}))
        self.assertEqual(bills(self.order), [(1, 401, 46, 225), (2, -201, -23, 0)])
        self.assertEqual([msg.event for msg in courier.deliveries], ["m1", "m2"])

    def test_over_return_restores_all_touched_holds(self):
        self.ok(handheld(1, 3))
        self.ok(handheld(2, 2))
        self.ok(handheld(3, 1, op="return", source="m1"))
        before = physical()
        self.assertEqual(self.post(handheld(4, 3, op="return", source="m1")),
                         (409, {"error": "quantity"}))
        self.assertEqual(physical(), before)
        self.assertEqual(Document.objects.count(), 3)
        self.assertEqual(len(courier.deliveries), 3)
        self.ok(handheld(4, 2, op="return", source="m1"))

    def test_shift_rollback_suppresses_advice_including_drained_messages(self):
        before = physical()
        with transaction.atomic():
            self.ok(handheld(1, 1))
            self.assertEqual(courier.deliveries, [])
            self.assertFalse(Document.objects.get().sent)
            transaction.set_rollback(True)
        self.assertEqual(physical(), before)
        self.assertFalse(Document.objects.exists())
        self.assertEqual(courier.deliveries, [])
        self.assertEqual(self.post(handheld(2, 1)), (202, ack(0, "waiting")))
        with transaction.atomic():
            self.ok(handheld(1, 1), cursor=2)
            self.assertEqual(courier.deliveries, [])
            self.assertEqual(Document.objects.filter(sent=False).count(), 2)
        self.assertEqual([msg.event for msg in courier.deliveries], ["m1", "m2"])

    def test_gateway_outage_does_not_poison_prefix_or_turn_replay_into_retry(self):
        self.assertEqual(self.post(handheld(2, 1)), (202, ack(0, "waiting")))
        # The stub owns delivery. Intercept at that boundary so direct imports
        # and keyword arguments have the same behavior as qualified calls.
        class Outbox(list):
            def append(self, advice):
                if advice.event == "m1":
                    raise courier.Unavailable
                super().append(advice)

        outbox = Outbox()
        with patch.object(courier, "deliveries", outbox):
            self.ok(handheld(1, 1), cursor=2)
        courier.deliveries.extend(outbox)
        self.assertEqual([msg.event for msg in courier.deliveries], ["m2"])
        self.assertEqual(self.status()["due"], 626)
        self.assertEqual(self.post(handheld(1, 1)), (200, ack(2, "duplicate")))
        self.assertEqual(len(courier.deliveries), 1)
        self.assertEqual(billing.retry("other"), 0)
        self.assertEqual(billing.retry("port", limit=1), 1)
        self.assertEqual(billing.retry("port", limit=1), 0)
        self.assertEqual([msg.event for msg in courier.deliveries], ["m2", "m1"])
        self.assertEqual(Document.objects.filter(sent=True).count(), 2)

    def test_retry_limit_counts_attempts_and_skips_archived_rows(self):
        for seq in range(1, 5):
            self.ok(handheld(seq, 1))
        Document.objects.update(sent=False)
        Document.objects.filter(packet__seq=1).update(archived=True)
        courier.deliveries.clear()
        attempts = []

        class Outbox(list):
            def append(self, advice):
                attempts.append(advice.event)
                if len(attempts) == 1:
                    raise courier.Unavailable
                super().append(advice)

        with patch.object(courier, "deliveries", Outbox()):
            self.assertEqual(billing.retry("port", limit=2), 1)
            self.assertEqual(attempts, ["m2", "m3"])
        self.assertEqual(billing.retry("port"), 2)
        self.assertEqual([msg.event for msg in courier.deliveries], ["m2", "m4"])
        self.assertFalse(Document.objects.get(packet__seq=1).sent)


HEADER = "shop,order,seq,event,issued,currency,goods,tax,freight,total\r\n"
LIGHTHOUSE_BILLS = [
    (1, 601, 70, 225), (2, 201, 23, 0), (3, -401, -47, 0),
    (4, -201, -23, 0), (5, -200, -23, 0), (6, 0, 0, -225),
]


class Stage4Concession(Desk):
    def test_last_cancellation_after_inspection_triggers_carriage_credit(self):
        Order.objects.filter(pk=self.order.pk).update(program="harbour")
        self.ok(handheld(1, 2))
        self.ok(handheld(2, 2, op="return", source="m1", reason="quarantine"))
        self.ok(handheld(3, 1, op="cancel"))
        self.assertEqual(self.status()["due"], 225)
        self.ok(handheld(4, 2, op="cancel"))
        self.assertEqual(bills(self.order), [
            (1, 401, 46, 225), (2, -401, -46, 0), (4, 0, 0, -225),
        ])
        self.assertEqual(self.status()["due"], 0)
        self.assertEqual(courier.deliveries[-1], courier.Advice("port", "P", "m4", "EUR", 0, 0, -225))

    def test_final_receipt_closes_entire_basket_not_one_promotion(self):
        sale = reserve("port", "Q", [
            BasketLine("free", "mask", 1, 0, 0),
            BasketLine("kit", "mask", 2, 51, 9),
        ], freight=48, program="harbour")
        stream = [
            handheld(1, 1, code="free"),
            handheld(2, 1, code="free", op="return", source="m1"),
            handheld(3, 1, code="kit", op="cancel"),
            handheld(4, 1, code="kit"),
            handheld(5, 1, code="kit", op="return", source="m4"),
        ]
        for i, payload in enumerate(stream, 1):
            self.assertEqual(intake.receive("port", "Q", payload), (201, ack(i)))
        self.assertEqual(bills(sale), [
            (1, 0, 0, 48), (2, 0, 0, 0), (4, 25, 4, 0), (5, -25, -4, -48),
        ])
        self.assertEqual(self.client.get("/ops/port/Q/").json()["due"], 0)

    def test_cancelled_order_and_free_carriage_never_create_extra_slip(self):
        Order.objects.update(program="harbour")
        self.ok(handheld(1, 5, op="cancel"))
        self.assertEqual(bills(self.order), [])
        Order.objects.filter(pk=self.neighbour.pk).update(freight=0)
        stream = [
            handheld(1, 1), handheld(2, 1, op="return", source="m1"),
            handheld(3, 3, op="cancel"),
        ]
        for i, payload in enumerate(stream, 1):
            self.assertEqual(intake.receive("port", "N", payload), (201, ack(i)))
        self.assertEqual(bills(self.neighbour), [(1, 150, 4, 0), (2, -150, -4, 0)])


class Stage4History(Desk):
    def test_page_can_start_mid_order_without_earlier_index_or_closing_balances(self):
        old = lighthouse()
        before = physical()
        self.assertEqual(repair.restore("wharf", "LT-803", after=2, limit=3), {"after": 5, "created": 3})
        self.assertEqual(bills(old), LIGHTHOUSE_BILLS[2:5])
        self.assertEqual(repair.restore("wharf", "LT-803", after=5), {"after": 6, "created": 1})
        self.assertEqual(repair.restore("wharf", "LT-803"), {"after": 6, "created": 2})
        self.assertEqual(repair.restore("wharf", "LT-803", after=21), {"after": 21, "created": 0})
        self.assertEqual(bills(old), LIGHTHOUSE_BILLS)
        self.assertEqual(Document.objects.filter(archived=True, sent=True).count(), 6)
        snapshot = rows(Document)
        self.assertEqual(repair.restore("wharf", "LT-803"), {"after": 6, "created": 0})
        self.assertEqual(physical(), before)
        self.assertEqual(rows(Document), snapshot)
        self.assertEqual(billing.retry("wharf"), 0)
        self.assertEqual(courier.deliveries, [])

    def test_matching_document_identity_and_unsent_status_survive_repair(self):
        old = lighthouse()
        kept = Document.objects.create(packet=old.packets.get(seq=1), goods=601, tax=70, freight=225)
        result = repair.restore("wharf", "LT-803", limit=2)
        self.assertEqual(result, {"after": 2, "created": 1})
        self.assertEqual(courier.deliveries, [])
        self.assertTrue(Document.objects.filter(pk=kept.pk, archived=False, sent=False).exists())
        self.assertTrue(Document.objects.filter(packet__seq=2, archived=True, sent=True).exists())
        self.assertEqual(billing.retry("wharf"), 1)
        self.assertEqual([item.event for item in courier.deliveries], ["D01"])

    def test_unexpected_tax_aborts_the_whole_recovery_page(self):
        old = lighthouse()
        Document.objects.create(packet=old.packets.get(seq=3), goods=-401, tax=-46, freight=0, sent=True)
        before = rows(Document)
        with self.assertRaises(repair.Mismatch):
            repair.restore("wharf", "LT-803", limit=4)
        self.assertEqual(rows(Document), before)
        self.assertEqual(courier.deliveries, [])

    def test_retail_concession_cannot_be_inferred_from_shop_or_retained_balance(self):
        old = lighthouse()
        Order.objects.filter(pk=old.pk).update(program="retail")
        packet = old.packets.get(seq=6)
        Document.objects.create(packet=packet, goods=0, tax=0, freight=-225, sent=True)
        with self.assertRaises(repair.Mismatch):
            repair.restore("wharf", old.code, after=5)
        Document.objects.filter(packet=packet).delete()
        self.assertEqual(repair.restore("wharf", old.code, after=5), {"after": 6, "created": 0})
        self.assertEqual(bills(old), [])

    def test_paused_physical_transfer_continues_with_gap_and_replayed_legacy_source(self):
        # Independent imported order with one dispatch, one unbilled cancellation
        # and a pending receipt already entered by the night operator.
        order = self.neighbour
        order.program, order.cursor = "harbour", 2
        order.save()
        hold = Hold.objects.get(line__order=order)
        hold.dispatched, hold.cancelled = 2, 1
        hold.save()
        Line.objects.filter(order=order).update(dispatched=2, cancelled=1)
        Bin.objects.filter(pk=hold.bin_id).update(on_hand=18, held=4)
        scans = [
            handheld(1, 2, when="2026-11-15T13:00:00+01:00"),
            handheld(2, 1, op="cancel"),
            handheld(4, 2, op="return", source="m1"),
        ]
        for body in scans:
            packet = Packet.objects.create(
                order=order, event=body["id"], seq=body["seq"], at=body["at"],
                op=body["op"], body=body, applied=body["seq"] <= 2,
            )
            if packet.seq == 1:
                Movement.objects.create(packet=packet, hold=hold, start=0, units=2)
            if packet.seq == 2:
                Movement.objects.create(packet=packet, hold=hold, start=3, units=1)
        before = physical()
        self.assertEqual(repair.restore("port", "N"), {"after": 2, "created": 1})
        self.assertEqual(physical(), before)
        self.assertEqual(bills(order), [(1, 300, 8, 10)])
        self.assertEqual(intake.receive("port", "N", relay(1, [("A", 1), ("A", 1)])),
                         (200, ack(2, "duplicate")))
        self.assertEqual(physical(), before)
        self.assertEqual(courier.deliveries, [])
        self.assertEqual(intake.receive("port", "N", handheld(3, 1, op="cancel")), (201, ack(4)))
        self.assertEqual(bills(order), [(1, 300, 8, 10), (4, -300, -8, -10)])
        self.assertEqual(courier.deliveries, [courier.Advice("port", "N", "m4", "EUR", -300, -8, -10)])
        self.assertEqual(repair.restore("port", "N"), {"after": 4, "created": 0})
        self.assertEqual(self.client.get("/ops/port/N/").json()["state"], "returned")


class Stage4Extract(Desk):
    def index(self, order, seq, when, *, applied=True, sent=True, archived=False):
        body = handheld(seq, 1, when=when)
        packet = Packet.objects.create(
            order=order, seq=seq, op="ship", event=body["id"], at=when,
            body=body, applied=applied,
        )
        Document.objects.create(packet=packet, goods=41, tax=3, freight=7,
                                sent=sent, archived=archived)

    def test_long_sunday_keeps_both_offsets_and_archived_credits(self):
        old = lighthouse()
        for seq, goods, tax, freight in LIGHTHOUSE_BILLS:
            Document.objects.create(packet=old.packets.get(seq=seq), goods=goods, tax=tax,
                                    freight=freight, sent=True, archived=True)
        expected = (
            HEADER
            + "wharf,LT-803,1,D01,2026-10-25T00:00:00+01:00,EUR,601,70,225,826\r\n"
            + "wharf,LT-803,2,D02,2026-10-25T01:15:00+01:00,EUR,201,23,0,201\r\n"
            + "wharf,LT-803,3,R01,2026-10-25T01:15:00+00:00,EUR,-401,-47,0,-401\r\n"
            + "wharf,LT-803,4,R02,2026-10-25T01:42:00+00:00,EUR,-201,-23,0,-201\r\n"
            + "wharf,LT-803,5,R03,2026-10-25T23:31:00+00:00,EUR,-200,-23,0,-200\r\n"
            + "wharf,LT-803,6,C01,2026-10-25T23:59:59+00:00,EUR,0,0,-225,-225\r\n"
        ).encode()
        self.assertEqual(self.client.get("/finance/wharf/2026-10-25.csv").content, expected)
        self.assertEqual(statements.render(old.shop, date(2026, 10, 25)), expected)
        self.assertEqual(statements.render(old.shop, date(2026, 10, 24)), HEADER.encode())

    def test_short_day_excludes_next_midnight_and_unapplied_legacy_stubs(self):
        self.index(self.order, 1, "2026-03-29T22:59:59.123456Z", sent=False)
        self.index(self.order, 2, "2026-03-29T23:00:00Z")
        self.index(self.order, 3, "2026-03-29T10:00:00Z", applied=False)
        self.index(self.neighbour, 1, "2026-03-29T00:00:00Z")
        self.index(self.neighbour, 2, "2026-03-28T23:59:59Z")
        elsewhere = Shop.objects.create(code="D", zone="Europe/Dublin")
        other = Order.objects.create(shop=elsewhere, code="P", freight=7)
        self.index(other, 1, "2026-03-29T06:00:00Z")
        self.assertEqual(statements.render(self.shop, date(2026, 3, 29)), (
            HEADER
            + "port,N,1,m1,2026-03-29T00:00:00+00:00,EUR,41,3,7,48\r\n"
            + "port,P,1,m1,2026-03-29T23:59:59.123456+01:00,EUR,41,3,7,48\r\n"
        ).encode())

    def test_busy_day_is_ordered_by_instant_code_and_numeric_revision_in_a_bounded_query_count(self):
        Shop.objects.filter(pk=self.shop.pk).update(zone="Asia/Kathmandu")
        for order in (self.order, self.neighbour):
            for seq in range(20, 0, -1):
                self.index(order, seq, "2026-09-01T20:15:00Z")
        expected = HEADER + "".join(
            f"port,{code},{seq},m{seq},2026-09-02T02:00:00+05:45,EUR,41,3,7,48\r\n"
            for code in ("N", "P") for seq in range(1, 21)
        )
        with CaptureQueriesContext(connection) as observed:
            result = self.client.get("/finance/port/2026-09-02.csv")
            body = result.content
        self.assertEqual(body, expected.encode())
        self.assertLessEqual(len(observed), 4)
