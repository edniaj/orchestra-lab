from django.test import Client, TransactionTestCase

from . import depot, dispatch
from .catalog import import_plan
from .models import Job, Lease, Packet, Studio


class RackSmoke(TransactionTestCase):
    def setUp(self):
        depot.reset()
        self.addCleanup(depot.reset)
        self.quay = Studio.objects.create(slug="quay")
        self.cape = Studio.objects.create(slug="cape")
        self.client = Client(HTTP_X_MACHINE="rack8", HTTP_X_BOOT="v4")
        self.job = Job.objects.create(studio=self.quay, code="wave", submitted=4, frames=["A"])

    def post(self, suffix, at, **data):
        return self.client.post("/farm/quay/" + suffix + "/", data,
                                content_type="application/json", HTTP_X_TICK=str(at))

    def start(self):
        return self.post("claim", 10, lanes=["gpu"]).json()["assignment"]

    def test_assignment(self):
        self.assertEqual(self.start(), {"job": "wave", "number": 1, "expires": 40, "frames": ["A"]})

    def test_lane_and_time(self):
        self.assertIsNone(self.post("claim", 3, lanes=["gpu"]).json()["assignment"])
        self.assertIsNone(self.post("claim", 4, lanes=["cpu"]).json()["assignment"])

    def test_empty_studio(self):
        self.assertIsNone(dispatch.claim(self.cape, "rack8", "v4", 100, ["gpu"]))

    def test_pulse_stays_local(self):
        self.start()
        response = self.client.post("/farm/cape/wave/1/pulse/", {}, content_type="application/json",
                                    HTTP_X_TICK="12")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Lease.objects.get().expires, 40)

    def test_flat_encoder(self):
        self.start()
        reply = self.post("wave/1/send", 15, id="msg", what="file", frame="A",
                          version=1, path="p", size=11)
        self.assertEqual(reply.json(), {"result": "new"})
        self.assertEqual(Packet.objects.get().slot, "file/A/1")

    def test_failed_render(self):
        self.start()
        self.post("wave/1/send", 11, receipt="bad", fault="disk")
        self.assertEqual(Lease.objects.get().state, "failed")
        self.assertEqual(depot.attempts, [])

    def test_preview(self):
        self.start()
        self.post("wave/1/send", 12, receipt="r1",
                  file={"name": "A", "revision": 1, "object": "obj7", "bytes": 140})
        self.post("wave/1/send", 13, receipt="r2", seal=[{"name": "A", "revision": 1}])
        self.assertEqual(Lease.objects.get().state, "finished")
        self.assertEqual(len(depot.stored), 2)
        sheet = self.client.get("/desk/quay/sheet/", HTTP_X_TICK="14")
        self.assertEqual(sheet.json()["rows"][0]["state"], "public")

    def test_fresh_sheet(self):
        reply = self.client.get("/desk/quay/sheet/", HTTP_X_TICK="4")
        self.assertEqual(reply.json(), {"as_of": 4, "rows": [
            {"job": "wave", "number": 0, "state": "ready", "wake": None,
             "waiting": [], "received": 0, "stored": 0},
        ]})

    def test_editorial_import(self):
        import_plan(self.cape, "solstice.jsonl")
        self.assertEqual(Job.objects.filter(studio=self.cape).count(), 2)
