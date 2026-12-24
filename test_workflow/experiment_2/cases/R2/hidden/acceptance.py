from datetime import date, time

from django.db import connection, transaction
from django.db.models.signals import post_save
from django.test import Client, TransactionTestCase
from django.test.utils import CaptureQueriesContext

from pilotapp import alerts, gateway
from pilotapp.models import Change, Network, Pattern, Pin, Receipt, Room, Series, Wakeup


def client(network="art", device="lobby"):
    return Client(HTTP_X_NETWORK=network, HTTP_X_DEVICE=device)


def row(key, origin, room, start, end):
    return dict(key=key, origin=origin, room=room, start=start + ":00Z", end=end + ":00Z")


def event(revision, key, image):
    return {"revision": revision, "key": key, "row": image}


def move(slot, room, day, wall, minutes=40):
    return dict(op="move", slot=slot, room=room, day=day, wall=wall, minutes=minutes)


def pattern(slot, room, wall, minutes=40, **extra):
    return dict(op="from", slot=slot, room=room, wall=wall, minutes=minutes, **extra)


def cancel(slot):
    return {"op": "cancel", "slot": slot}


def restore(slot):
    return {"op": "restore", "slot": slot}


def database():
    return {
        model.__name__: list(model.objects.order_by("pk").values())
        for model in (Network, Room, Series, Pattern, Pin, Change, Receipt, Wakeup)
    }


WINDOW = {"start": "2026-06-01T00:00Z", "end": "2026-07-01T00:00Z"}


class Studio(TransactionTestCase):
    def setUp(self):
        gateway.published.clear()
        gateway.offline.clear()
        self.addCleanup(gateway.published.clear)
        self.addCleanup(gateway.offline.clear)
        self.desk = client()
        self.network = Network.objects.create(slug="art", revision=41)
        self.east = Room.objects.create(
            network=self.network, code="A", zone="America/New_York", reset_minutes=20,
        )
        self.west = Room.objects.create(network=self.network, code="B", zone="America/Denver")
        self.annex = Room.objects.create(network=self.network, code="C", zone="UTC")
        self.remote = Network.objects.create(slug="film")
        self.other = Room.objects.create(network=self.remote, code="A", zone="UTC")
        self.private = Room.objects.create(network=self.remote, code="D", zone="UTC")

    def series(self, code="line", room=None, **fields):
        room = room or self.east
        params = dict(
            network=room.network, code=code, first=date(2026, 6, 1), weekdays=[1],
            count=4, wall=time(9), minutes=40, room=room,
        )
        return Series.objects.create(**{**params, **fields})

    def calendar(self, start=WINDOW["start"], end=WINDOW["end"], **query):
        response = self.desk.get("/ops/calendar/", {"start": start, "end": end, **query})
        self.assertEqual(response.status_code, 200)
        return response.json()["rows"]

    def board(self, room, day):
        return self.desk.get(f"/boards/{room}/{day}/").json()["blocks"]

    def edit(self, *changes, version=1, ticket="tour", code="line", guest=None, status=200):
        response = (guest or self.desk).post(
            f"/ops/{code}/edit/",
            {"version": version, "ticket": ticket, "changes": changes},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, status, response.content[:200])
        return response.json()

    def sync(self, room, *, guest=None, status=200, **params):
        response = (guest or self.desk).get(f"/boards/{room}/", {**WINDOW, **params})
        self.assertEqual(response.status_code, status, response.content[:200])
        return response.json()


class Stage1Calendar(Studio):
    def test_tenant_and_intersection_include_the_tail_only(self):
        self.series(count=1)
        self.series(room=self.other, count=1, wall=time(13))
        self.series("adjacent", self.west, count=1, wall=time(7, 50))
        self.assertEqual(
            self.calendar("2026-06-01T09:39:59-04:00", "2026-06-01T13:50Z"),
            [row("line~1", "2026-06-01", "A", "2026-06-01T13:00", "2026-06-01T13:40")],
        )
        self.assertEqual(self.calendar("2026-06-01T13:40Z", "2026-06-01T13:50Z"), [])

    def test_import_week_is_monday_based_before_first_eligible_date(self):
        series = self.series(
            first=date(2026, 6, 5), weekdays=[3, 1], stride=2, count=4, room=self.annex,
        )
        Pin.objects.create(series=series, slot=2)
        self.assertEqual(
            [(r["key"], r["origin"]) for r in self.calendar(end="2026-07-05T00:00Z")],
            [("line~1", "2026-06-15"), ("line~3", "2026-06-29"), ("line~4", "2026-07-01")],
        )

    def test_local_board_keeps_both_offsets_on_repeated_hour(self):
        self.series(first=date(2026, 11, 1), weekdays=[7], wall=time(0, 55), minutes=90, count=1)
        self.assertEqual(self.board("A", "2026-11-01"), [{
            "key": "line~1", "opens": "2026-11-01T00:55:00-04:00",
            "closes": "2026-11-01T01:25:00-05:00",
        }])

    def test_night_watch_survives_a_local_midnight(self):
        self.series(wall=time(23, 50), minutes=45, count=1)
        expected = [{
            "key": "line~1", "opens": "2026-06-01T23:50:00-04:00",
            "closes": "2026-06-02T00:35:00-04:00",
        }]
        self.assertEqual(self.board("A", "2026-06-02"), expected)
        self.assertEqual(self.board("A", "2026-06-01"), expected)

    def test_named_series_uses_later_copy_even_in_a_different_room(self):
        self.series(
            room=self.west, zone="America/New_York", first=date(2026, 11, 1),
            weekdays=[7], wall=time(1, 15), count=1,
        )
        self.assertEqual(self.calendar("2026-11-01T00:00Z", "2026-11-02T00:00Z"), [
            row("line~1", "2026-11-01", "B", "2026-11-01T06:15", "2026-11-01T06:55")
        ])

    def test_half_hour_transition_rolls_forward_by_gap_and_preserves_elapsed_time(self):
        self.east.zone = "Australia/Lord_Howe"
        self.east.save()
        self.series(first=date(2026, 10, 4), weekdays=[7], wall=time(2, 15), count=1)
        self.assertEqual(self.board("A", "2026-10-04"), [{
            "key": "line~1", "opens": "2026-10-04T02:45:00+11:00",
            "closes": "2026-10-04T03:25:00+11:00",
        }])

    def test_later_copy_is_not_assumed_an_hour_apart(self):
        self.series(
            zone="Australia/Lord_Howe", first=date(2026, 4, 5), weekdays=[7],
            wall=time(1, 45), count=1,
        )
        self.assertEqual(self.calendar("2026-04-04T00:00Z", "2026-04-05T00:00Z"), [
            row("line~1", "2026-04-05", "A", "2026-04-04T15:15", "2026-04-04T15:55")
        ])

    def test_a_march_pin_can_occupy_june_without_moving_the_rest_of_the_series(self):
        series = self.series(first=date(2026, 3, 2), count=3)
        Pin.objects.create(
            series=series, slot=3, day=date(2026, 6, 2), wall=time(7), room=self.west, minutes=65,
        )
        self.assertEqual(self.calendar(room="A"), [])
        self.assertEqual(self.calendar(room="B"), [
            row("line~3", "2026-03-16", "B", "2026-06-02T13:00", "2026-06-02T14:05")
        ])

    def test_pattern_changes_the_destination_even_when_a_pin_hides_its_first_slot(self):
        series = self.series()
        Pattern.objects.create(series=series, slot=2, room=self.west, wall=time(9), minutes=50)
        Pin.objects.create(series=series, slot=2)
        Pin.objects.create(
            series=series, slot=4, room=self.annex, day=date(2026, 6, 10),
            wall=time(15), minutes=20,
        )
        self.assertEqual([r["key"] for r in self.calendar()], ["line~1", "line~4", "line~3"])
        self.assertEqual(self.calendar(room="B"), [
            row("line~3", "2026-06-15", "B", "2026-06-15T15:00", "2026-06-15T15:50")
        ])

    def test_room_screen_render_has_a_bounded_database_cost(self):
        for n in range(15):
            series = self.series(str(n), count=9)
            Pattern.objects.create(series=series, slot=4, room=self.west, wall=time(9), minutes=50)
            Pin.objects.create(series=series, slot=3)
        with CaptureQueriesContext(connection) as reads:
            self.assertEqual(len(self.board("A", "2026-06-01")), 15)
        self.assertLessEqual(len(reads), 8)

    def test_calendar_render_has_a_bounded_database_cost(self):
        for n in range(12):
            self.series(str(n), count=16)
        with CaptureQueriesContext(connection) as reads:
            rows = self.calendar()
        self.assertEqual(len(rows), 60)
        self.assertEqual([r["key"] for r in rows[:4]], ["0~1", "10~1", "11~1", "1~1"])
        self.assertLessEqual(len(reads), 8)


class Stage2Edits(Studio):
    def test_new_pattern_stops_at_the_next_booking_agreement(self):
        series = self.series(count=6)
        Pattern.objects.create(series=series, slot=5, room=self.annex, wall=time(17), minutes=65)
        Pin.objects.create(series=series, slot=2)
        Pin.objects.create(
            series=series, slot=4, room=self.annex, day=date(2026, 6, 28),
            wall=time(7, 30), minutes=20,
        )
        self.assertEqual(self.edit(pattern(2, "B", "11:00")), {
            "version": 2, "revision": 42, "changed": ["line~3"],
        })
        self.assertEqual(
            [(r["key"], r["room"]) for r in self.calendar(end="2026-07-20T00:00Z")],
            [("line~1", "A"), ("line~3", "B"), ("line~4", "C"), ("line~5", "C"), ("line~6", "C")],
        )
        self.edit(restore(2), restore(4), version=2, ticket="resume")
        self.assertEqual([r["key"] for r in self.calendar(room="B")], ["line~2", "line~3", "line~4"])
        series.refresh_from_db()
        self.assertEqual((series.wall, series.room, series.count), (time(9), self.east, 6))

    def test_final_state_allows_swap_then_compares_with_the_original_once(self):
        self.series()
        reply = self.edit(
            move(2, "A", "2026-06-01", "09:00"), move(1, "A", "2026-06-08", "09:00"),
            cancel(3), restore(3),
        )
        self.assertEqual(reply, {"version": 2, "revision": 42, "changed": ["line~1", "line~2"]})
        self.assertEqual([r["key"] for r in self.calendar()][:2], ["line~2", "line~1"])

    def test_target_against_itself_is_a_real_collision(self):
        self.series()
        snapshot = database()
        result = self.edit(move(3, "A", "2026-06-01", "09:59"), status=409)
        self.assertEqual(result, {"error": "occupied"})
        self.assertEqual(database(), snapshot)
        self.assertEqual(gateway.published, [])

    def test_unrelated_legacy_overlap_and_foreign_tenant_do_not_block_a_clean_edit(self):
        self.series(count=2)
        self.series("extra", self.west, count=1)
        self.series("legacy", self.west, count=1)
        self.series("line", self.other, count=1, wall=time(14))
        reply = self.edit(move(2, "A", "2026-06-01", "10:00"))
        self.assertEqual(reply["changed"], ["line~2"])
        self.assertEqual(Series.objects.get(network=self.remote).version, 1)

    def test_another_series_pinned_into_target_room_blocks_reset_then_allows_exact_touch(self):
        self.series(count=1)
        visitor = self.series("visiting", self.annex, count=1, zone="UTC")
        Pin.objects.create(
            series=visitor, slot=1, room=self.east, day=date(2026, 6, 3),
            wall=time(14), minutes=40,
        )
        before = database()
        self.edit(move(1, "A", "2026-06-03", "09:01"), status=409)
        self.assertEqual(database(), before)
        self.edit(move(1, "A", "2026-06-03", "09:00"))
        self.assertEqual([r["start"] for r in self.calendar()], [
            "2026-06-03T13:00:00Z", "2026-06-03T14:00:00Z",
        ])

    def test_restore_rechecks_the_pattern_hidden_below_a_cancellation(self):
        target = self.series()
        Pin.objects.create(series=target, slot=4)
        Pattern.objects.create(series=target, slot=4, room=self.west, wall=time(11), minutes=100)
        self.series("cinema", self.west, first=date(2026, 6, 15), wall=time(12))
        snapshot = database()
        self.edit(cancel(1), restore(4), status=409)
        self.assertEqual(database(), snapshot)

    def test_validation_at_tail_leaves_neither_mutation_nor_ticket(self):
        self.series(count=1)
        before = database()
        bad = move(1, "B", "2026-02-29", "10:00")
        self.assertEqual(self.edit(cancel(1), bad, status=400), {"error": "command"})
        self.assertEqual(database(), before)
        self.edit(cancel(1))

    def test_foreign_room_is_a_command_error_without_a_partial_schedule(self):
        self.series()
        initial = database()
        self.assertEqual(self.edit(cancel(1), pattern(2, "D", "10:00"), status=400), {"error": "command"})
        self.assertEqual(database(), initial)

    def test_strict_desk_schema_rejects_coercion_and_unknown_operations(self):
        self.series()
        before = database()
        for op in (
            cancel(True), cancel(5), cancel("3"), {**restore(2), "day": "2026-06-01"},
            pattern(2, "B", "0900"), pattern(2, "B", "09:00:00"), pattern(1, "B", "07:00", 1441),
            pattern(1, "B", "07:00", True), move(3, "A", "20260603", "09:00"),
            move(3, "B", "2100-01-02", "17:00"), {"op": "delay", "slot": 1},
        ):
            self.assertEqual(self.edit(op, status=400), {"error": "command"}, op)
            self.assertEqual(database(), before)

    def test_version_and_empty_batches_are_not_successes(self):
        self.series()
        before = database()
        self.assertEqual(self.edit(cancel(1), version=4, status=409), {"error": "stale"})
        self.assertEqual(self.edit(status=400), {"error": "command"})
        self.assertEqual(self.edit(cancel(1), version=True, status=400), {"error": "command"})
        self.assertEqual(self.edit(cancel(1), ticket="   ", status=400), {"error": "command"})
        self.assertEqual(database(), before)

    def test_no_effect_still_records_operator_acceptance(self):
        self.series()
        self.assertEqual(self.edit(cancel(1), restore(1)), {"version": 2, "revision": 42, "changed": []})
        self.assertEqual(Change.objects.count(), 0)
        self.assertEqual(gateway.published, [])
        self.assertEqual(self.calendar()[0]["key"], "line~1")

class Stage3Dispatch(Studio):
    def test_reconnect_replays_prior_response_after_intervening_acceptance(self):
        self.series()
        request = move(1, "B", "2026-06-03", "12:00")
        first = self.edit(request)
        self.edit(cancel(2), version=2, ticket="later")
        state = database()
        published = gateway.published[:]
        replay = self.edit(dict(reversed(list(request.items()))))
        self.assertEqual(replay, first)
        self.assertEqual(database(), state)
        self.assertEqual(gateway.published, published)
        self.assertEqual(Receipt.objects.count(), 2)

    def test_ticket_is_scoped_to_device_and_network_and_covers_route_and_version(self):
        self.series()
        self.series("night", self.west)
        self.series("line", self.other)
        self.edit(cancel(1))
        for params in ({"version": 2}, {"code": "night"}):
            self.assertEqual(self.edit(cancel(1), status=409, **params), {"error": "ticket"})
        self.assertEqual(self.edit(cancel(2), status=409), {"error": "ticket"})
        self.edit(cancel(2), guest=client(device="kiosk"), version=2)
        self.edit(cancel(1), guest=client(network="film"))
        self.assertEqual(Receipt.objects.count(), 3)
        self.assertEqual(Network.objects.get(pk=self.remote.pk).revision, 1)
        self.assertEqual(Network.objects.get(pk=self.network.pk).revision, 43)

    def test_altering_array_order_or_number_type_cannot_replay_a_ticket(self):
        self.series()
        self.edit(cancel(1), restore(1))
        state = database()
        for ops in ([restore(1), cancel(1)], [cancel(True), restore(1)]):
            self.assertEqual(self.edit(*ops, status=409), {"error": "ticket"})
        self.assertEqual(database(), state)

    def test_change_log_only_contains_changed_images_in_numeric_slot_order(self):
        self.series(count=11)
        reply = self.edit(cancel(10), cancel(4), restore(4), move(2, "B", "2026-06-06", "08:15"))
        self.assertEqual(reply["changed"], ["line~2", "line~10"])
        self.assertEqual(list(Change.objects.order_by("position").values_list(
            "network_id", "revision", "position", "before", "after",
        )), [
            (self.network.pk, 42, 1,
             row("line~2", "2026-06-08", "A", "2026-06-08T13:00", "2026-06-08T13:40"),
             row("line~2", "2026-06-08", "B", "2026-06-06T14:15", "2026-06-06T14:55")),
            (self.network.pk, 42, 2,
             row("line~10", "2026-08-03", "A", "2026-08-03T13:00", "2026-08-03T13:40"), None),
        ])

    def test_multi_room_diff_is_frozen_and_waits_for_outer_commit(self):
        self.series()
        with transaction.atomic():
            self.edit(cancel(3), move(2, "B", "2026-06-01", "13:00"), move(1, "A", "2026-06-04", "09:00"))
            self.edit(restore(2), version=2, ticket="back")
            self.assertEqual(gateway.published, [])
            self.assertEqual(Wakeup.objects.filter(delivered=False, attempts=0).count(), 4)
            self.assertEqual(Receipt.objects.count(), 2)
        self.assertEqual(gateway.published, [
            gateway.Alert("art", "A", 42, ("line~2", "line~3"), ("line~1",)),
            gateway.Alert("art", "B", 42, (), ("line~2",)),
            gateway.Alert("art", "A", 43, (), ("line~2",)),
            gateway.Alert("art", "B", 43, ("line~2",), ()),
        ])
        self.assertEqual(Wakeup.objects.filter(delivered=True, attempts=1).count(), 4)

    def test_savepoint_abort_releases_ticket_and_leaks_nothing(self):
        self.series()
        state = database()
        with transaction.atomic():
            with transaction.atomic():
                self.edit(cancel(1))
                transaction.set_rollback(True)
            self.assertEqual(database(), state)
            self.assertEqual(gateway.published, [])
            self.edit(cancel(2))
        self.assertEqual(gateway.published, [gateway.Alert("art", "A", 42, ("line~2",), ())])
        self.assertEqual(Receipt.objects.count(), 1)

    def test_rejected_database_write_rolls_back_the_whole_plan(self):
        self.series()
        state = database()

        def reject(sender, instance, **kwargs):
            raise RuntimeError("history offline")

        post_save.connect(reject, sender=Change)
        try:
            with self.assertRaisesRegex(RuntimeError, "history offline"):
                self.edit(cancel(1), cancel(2))
        finally:
            post_save.disconnect(reject, sender=Change)
        self.assertEqual(database(), state)
        self.assertEqual(gateway.published, [])
        self.edit(cancel(2))
        self.assertEqual(Change.objects.count(), 1)

    def test_broker_downtime_preserves_order_per_room_without_stalling_siblings(self):
        self.series()
        gateway.offline.add(("art", "A"))
        first = self.edit(move(1, "B", "2026-06-04", "12:00"))
        self.assertEqual(first["revision"], 42)
        self.assertEqual(gateway.published, [gateway.Alert("art", "B", 42, (), ("line~1",))])
        self.edit(cancel(2), version=2, ticket="next")
        self.assertEqual(list(Wakeup.objects.filter(room_code="A").order_by("revision").values_list(
            "revision", "attempts", "delivered",
        )), [(42, 2, False), (43, 0, False)])
        snapshot = database()
        self.edit(move(1, "B", "2026-06-04", "12:00"))
        self.assertEqual(database(), snapshot)
        gateway.offline.clear()
        alerts.drain(self.network.pk)
        alerts.drain(self.network.pk)
        self.assertEqual(gateway.published[1:], [
            gateway.Alert("art", "A", 42, ("line~1",), ()),
            gateway.Alert("art", "A", 43, ("line~2",), ()),
        ])
        self.assertEqual(list(Wakeup.objects.filter(room_code="A").order_by("revision").values_list(
            "attempts", "delivered",
        )), [(3, True), (1, True)])

    def test_drain_skips_foreign_rows_and_stops_only_the_failed_room(self):
        for network, room, revision in (
            (self.remote, "B", 1), (self.network, "A", 1),
            (self.network, "B", 1), (self.network, "B", 2), (self.network, "A", 2),
        ):
            Wakeup.objects.create(
                network=network, room_code=room, revision=revision, refresh=["line~1"], drops=[],
            )
        gateway.offline.add(("art", "A"))
        alerts.drain(self.network.pk)
        self.assertEqual(gateway.published, [
            gateway.Alert("art", "B", 1, (), ("line~1",)),
            gateway.Alert("art", "B", 2, (), ("line~1",)),
        ])
        self.assertEqual(Wakeup.objects.get(network=self.remote).attempts, 0)


class Stage4Tablets(Studio):
    def test_guest_residency_replaces_internal_points_then_resumes_the_unpinned_pattern(self):
        series = self.series(count=7)
        Pattern.objects.create(series=series, slot=3, room=self.west, wall=time(15), minutes=30)
        Pattern.objects.create(series=series, slot=7, room=self.east, wall=time(14), minutes=90)
        Pin.objects.create(series=series, slot=4)
        Pin.objects.create(
            series=series, slot=5, room=self.annex, day=date(2026, 6, 28),
            wall=time(18), minutes=20,
        )
        reply = self.edit(pattern(2, "C", "10:00", through=4))
        self.assertEqual(reply["changed"], ["line~2", "line~3"])
        self.edit(restore(4), restore(5), version=2, ticket="check")
        self.assertEqual([r["start"] for r in self.calendar(end="2026-07-31T00:00Z")], [
            "2026-06-01T13:00:00Z", "2026-06-08T10:00:00Z", "2026-06-15T10:00:00Z",
            "2026-06-22T10:00:00Z", "2026-06-29T21:00:00Z", "2026-07-06T21:00:00Z",
            "2026-07-13T18:00:00Z",
        ])

    def test_back_to_back_guest_runs_each_resume_the_preceding_plan(self):
        self.series(count=5)
        self.edit(
            pattern(1, "B", "09:00"), pattern(2, "C", "11:00", through=4),
            pattern(3, "A", "10:00", through=3),
        )
        self.assertEqual([r["room"] for r in self.calendar()], ["B", "C", "A", "C", "B"])
        self.edit(pattern(5, "C", "10:00", through=5), version=2, ticket="end")
        self.assertFalse(Pattern.objects.filter(slot__gt=5).exists())
        self.assertEqual([r["room"] for r in self.calendar()], ["B", "C", "A", "C", "C"])

    def test_invalid_guest_run_end_does_not_consume_the_command(self):
        self.series()
        before = database()
        for through in (1, 5, True, "4", None):
            self.edit(cancel(1), pattern(2, "B", "09:00", through=through), status=400)
            self.assertEqual(database(), before)
        self.edit(pattern(2, "B", "09:00", through=3))

    def test_first_bell_exception_only_applies_to_floating_clocks_at_destination(self):
        self.east.first_bell = True
        self.east.save()
        self.series("anchor", room=self.east, zone="America/New_York", count=1)
        self.series("line", room=self.annex, count=1)
        for code in ("line", "anchor"):
            self.edit(move(1, "A", "2026-11-01", "01:15", 30), code=code, ticket=code)
        self.assertEqual(self.board("A", "2026-11-01"), [
            {"key": "line~1", "opens": "2026-11-01T01:15:00-04:00", "closes": "2026-11-01T01:45:00-04:00"},
            {"key": "anchor~1", "opens": "2026-11-01T01:15:00-05:00", "closes": "2026-11-01T01:45:00-05:00"},
        ])
        updates = self.sync("A", after=41, start="2026-11-01T05:29Z", end="2026-11-01T06:46Z")
        self.assertEqual([r["row"]["start"] for r in updates["events"]], [
            "2026-11-01T05:15:00Z", "2026-11-01T06:15:00Z",
        ])

    def test_cross_room_move_emits_a_drop_then_restoring_reinstates_the_old_key(self):
        self.series(count=1)
        self.edit(move(1, "B", "2026-06-03", "11:00"))
        self.edit(restore(1), ticket="return", version=2)
        self.assertEqual(self.sync("A", after=41), {
            "events": [
                event(42, "line~1", None), event(43, "line~1", row(
                    "line~1", "2026-06-01", "A", "2026-06-01T13:00", "2026-06-01T13:40"
                )),
            ],
            "next": None, "watermark": 43,
        })
        self.assertEqual(self.sync("B", after=41), {
            "events": [
                event(42, "line~1", row(
                    "line~1", "2026-06-01", "B", "2026-06-03T17:00", "2026-06-03T17:40"
                )), event(43, "line~1", None),
            ],
            "next": None, "watermark": 43,
        })

    def test_history_is_replayed_as_stored_across_a_policy_change(self):
        early = row("relay~7", "2026-05-01", "A", "2026-05-31T23:50", "2026-06-01T00:10")
        late = row("relay~7", "2026-05-01", "A", "2026-07-01T00:00", "2026-07-01T00:20")
        for revision, old, new in [(39, None, early), (40, early, late), (41, late, None)]:
            Change.objects.create(
                network=self.network, revision=revision, position=1, before=old, after=new,
            )
        self.assertEqual(self.sync("A", after=38), {
            "events": [event(39, "relay~7", early), event(40, "relay~7", None)],
            "next": None, "watermark": 41,
        })

    def test_parked_page_stays_on_its_original_fence_during_a_new_edit(self):
        self.series()
        self.edit(pattern(1, "A", "12:00"))
        first = self.sync("A", after=41, limit=2)
        self.assertEqual(first["watermark"], 41)
        self.assertTrue(first["next"])
        self.assertEqual([e["key"] for e in first["events"]], ["line~1", "line~2"])
        self.edit(cancel(4), ticket="revise", version=2)
        second = self.sync("A", next=first["next"], limit=10, start="2026-06-01T02:00+02:00")
        self.assertEqual(second, {
            "events": [
                event(42, "line~3", row("line~3", "2026-06-15", "A", "2026-06-15T16:00", "2026-06-15T16:40")),
                event(42, "line~4", row("line~4", "2026-06-22", "A", "2026-06-22T16:00", "2026-06-22T16:40")),
            ],
            "watermark": 42, "next": None,
        })
        self.assertEqual(self.sync("A", next=first["next"], limit=2), second)
        self.assertEqual(self.sync("A", after=42), {
            "events": [event(43, "line~4", None)], "watermark": 43, "next": None,
        })

    def test_invisible_changes_do_not_take_page_capacity_or_create_an_empty_extra_page(self):
        self.series(count=4)
        self.series("visit", self.west, count=1)
        self.edit(cancel(1), code="visit")
        self.edit(cancel(1), cancel(2), cancel(3), ticket="batch")
        self.edit(restore(1), code="visit", ticket="end", version=2)
        self.edit(restore(4), ticket="no-op", version=2)
        self.assertEqual(self.sync("A", limit=3, after=41), {
            "events": [event(43, f"line~{i}", None) for i in (1, 2, 3)],
            "watermark": 45, "next": None,
        })
        self.assertEqual(self.sync("C", limit=1, after=41), {"events": [], "next": None, "watermark": 45})

    def test_cursor_rejects_another_room_network_or_window(self):
        self.series()
        self.edit(cancel(1), cancel(2))
        token = self.sync("A", after=41, limit=1)["next"]
        self.assertTrue(token)
        for room, kwargs in (
            ("A", {"guest": client("film")}), ("B", {}), ("A", {"end": "2026-06-30T00:00Z"}),
            ("A", {"after": 41}),
        ):
            self.assertEqual(self.sync(room, next=token, status=400, **kwargs), {"error": "cursor"})

    def test_bad_watermarks_or_pages_never_restart_from_zero(self):
        for options in (
            {}, {"next": "obsolete"}, {"after": 0, "limit": 0}, {"after": 42},
            {"after": -1}, {"after": 41, "limit": 101}, {"after": "17.1"},
        ):
            self.assertEqual(self.sync("A", status=400, **options), {"error": "cursor"})

    def test_replayed_pages_converge_with_calendar_after_guest_run_and_retries(self):
        self.series(count=5)
        cached = {r["key"]: r for r in self.calendar(room="A")}
        self.edit(cancel(2), pattern(1, "B", "09:00", through=3))
        self.edit(restore(2), move(3, "A", "2026-06-30", "19:45"), ticket="b", version=2)
        self.edit(cancel(2), pattern(1, "B", "09:00", through=3))
        self.edit(restore(3), pattern(2, "A", "15:00", through=2), ticket="c", version=3)
        query = {"after": 41}
        for _ in range(12):
            page = self.sync("A", limit=1, **query)
            for change in page["events"]:
                if change["row"] is None:
                    cached.pop(change["key"], None)
                else:
                    cached[change["key"]] = change["row"]
            if page["next"] is None:
                break
            query = {"next": page["next"]}
        self.assertIsNone(page["next"])
        self.assertEqual(page["watermark"], 44)
        self.assertEqual(cached, {r["key"]: r for r in self.calendar(room="A")})
        self.assertEqual(set(cached), {"line~2", "line~4", "line~5"})
