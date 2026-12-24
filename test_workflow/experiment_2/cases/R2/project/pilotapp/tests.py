from datetime import date, time

from django.test import Client, TestCase

from .models import Network, Pin, Room, Series


class StudioSmokeTests(TestCase):
    def setUp(self):
        self.club = Network.objects.create(slug="lantern")
        self.room = Room.objects.create(network=self.club, code="gallery", zone="Europe/London")
        self.group = Series.objects.create(
            network=self.club, code="film", room=self.room, first=date(2026, 2, 3),
            weekdays=[2, 4], count=3, wall=time(15), minutes=75,
        )
        self.desk = Client(HTTP_X_NETWORK="lantern", HTTP_X_DEVICE="01")
        self.query = {"start": "2026-02-01T00:00Z", "end": "2026-03-01T00:00Z"}
        self.body = {"ticket": "week1", "version": 1, "changes": [{"op": "cancel", "slot": 1}]}

    def post(self, **changes):
        return self.desk.post(
            "/ops/film/edit/", {**self.body, **changes}, content_type="application/json",
        )

    def test_upstream_identity_is_required(self):
        self.assertEqual(self.client.get("/ops/calendar/", self.query).status_code, 404)
        self.assertEqual(self.client.get("/boards/gallery/2026-02-03/").status_code, 404)

    def test_two_classes_per_week(self):
        diary = self.desk.get("/ops/calendar/", self.query).json()
        self.assertEqual(diary["revision"], 0)
        self.assertEqual([card["origin"] for card in diary["rows"]], [
            "2026-02-03", "2026-02-05", "2026-02-10",
        ])
        self.assertEqual(diary["rows"][0], {
            "key": "film~1", "origin": "2026-02-03", "room": "gallery",
            "start": "2026-02-03T15:00:00Z", "end": "2026-02-03T16:15:00Z",
        })

    def test_board_has_a_local_clock(self):
        self.assertEqual(self.desk.get("/boards/gallery/2026-02-05/").json(), {
            "room": "gallery", "day": "2026-02-05", "blocks": [{
                "key": "film~2", "opens": "2026-02-05T15:00:00+00:00",
                "closes": "2026-02-05T16:15:00+00:00",
            }],
        })

    def test_end_is_exclusive(self):
        result = self.desk.get("/ops/calendar/", {**self.query, "end": "2026-02-03T15:00Z"})
        self.assertEqual(result.json()["rows"], [])

    def test_bad_range(self):
        for start in ("2026-01-01", "2026-03-01T01:00+01:00", "2026-04-02T18:00Z"):
            response = self.desk.get("/ops/calendar/", {**self.query, "start": start})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json(), {"error": "range"})

    def test_unknown_destination(self):
        self.assertEqual(self.desk.get("/boards/darkroom/2026-02-03/").status_code, 404)
        self.assertEqual(self.desk.get("/ops/calendar/", {**self.query, "room": "x"}).status_code, 404)

    def test_another_network_has_its_own_catalogue(self):
        Network.objects.create(slug="umbrella")
        elsewhere = Client(HTTP_X_NETWORK="umbrella", HTTP_X_DEVICE="01")
        self.assertEqual(elsewhere.get("/ops/calendar/", self.query).json()["rows"], [])
        response = elsewhere.post("/ops/film/edit/", self.body, content_type="application/json")
        self.assertEqual(response.status_code, 404)

    def test_readonly_methods_on_displays(self):
        self.assertEqual(self.desk.post("/boards/gallery/", self.query).status_code, 405)
        self.assertEqual(self.desk.get("/ops/film/edit/").status_code, 405)

    def test_cancel_one(self):
        self.assertEqual(self.post().json(), {"revision": 1, "version": 2, "changed": ["film~1"]})
        self.assertEqual(self.desk.get("/boards/gallery/2026-02-03/").json()["blocks"], [])
        self.assertEqual(self.desk.get("/ops/calendar/", self.query).json()["rows"][0]["key"], "film~2")

    def test_room_receives_a_cancellation(self):
        self.post()
        page = self.desk.get("/boards/gallery/", {**self.query, "after": 0}).json()
        self.assertEqual(page, {
            "events": [{"revision": 1, "key": "film~1", "row": None}], "next": None, "watermark": 1,
        })

    def test_decline_obsolete_edit(self):
        response = self.post(version=19)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {"error": "stale"})
        self.assertFalse(Pin.objects.exists())

    def test_restore_cancelled_booking(self):
        Pin.objects.create(series=self.group, slot=1)
        response = self.post(changes=[{"op": "restore", "slot": 1}])
        self.assertEqual(response.json()["changed"], ["film~1"])
        self.assertEqual(len(self.desk.get("/boards/gallery/2026-02-03/").json()["blocks"]), 1)
