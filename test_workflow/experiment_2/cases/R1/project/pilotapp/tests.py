"""Smoke checks shipped with the embedded reader."""

import csv
import json
from io import StringIO

from django.test import TestCase

from .boards import publish
from .calendar import DATA
from .clock import instant, stamp
from .consensus import expectations
from .feeds import Rejected, ingest
from .models import Edition, Packet
from .outcomes import comparison

KEY = "NIM/FY27Q1/sales"
AT = "2026-04-17T14:00:00Z"


def opening():
    with (DATA / "opening.jsonl").open(encoding="utf-8") as archive:
        return [json.loads(line) for line in archive]


class ArchiveTests(TestCase):
    def test_load_and_resend(self):
        self.assertEqual(ingest(opening()), {"inserted": 4, "replayed": 0})
        self.assertEqual(ingest(opening()), {"inserted": 0, "replayed": 4})
        self.assertEqual(Packet.objects.count(), 4)
        self.assertEqual(Packet.objects.get(token="nim-621").wire, opening()[2])

    def test_bad_denomination(self):
        with self.assertRaises(Rejected):
            ingest([dict(opening()[0], unit="pct")])
        self.assertFalse(Packet.objects.exists())

    def test_clocks_keep_precision(self):
        self.assertEqual(stamp(instant("2026-04-02T01:00:00.000125+02:00")),
                         "2026-04-01T23:00:00.000125Z")
        with self.assertRaises(ValueError):
            instant("2026-04-01T13:00:00")

    def test_fix_key(self):
        ingest(opening())
        packet = Packet.objects.get(kind="fix")
        self.assertEqual((packet.instrument, packet.bucket, packet.measure),
                         ("EURUSD", "2026-03-30", "fx"))


class OpeningDayTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ingest(opening())

    def test_workbook(self):
        sheet = expectations(KEY, AT)
        self.assertEqual(sheet, {
            "status": "ready", "median": "100.0000", "low": "93.5000",
            "high": "106.5000",
            "contributors": [
                {"desk": "Reed", "id": "nim-621", "source": "reed",
                 "value": "106.5000", "fx": "cash-1"},
                {"desk": "Ridge", "id": "nim-529", "source": "ridge",
                 "value": "93.5000", "fx": None},
            ],
            "excluded": [],
        })

    def test_comparison(self):
        self.assertEqual(comparison(KEY, AT), {
            "key": KEY, "as_of": AT, "currency": "USD", "status": "beat",
            "first": "nim-843", "locked_at": "2026-04-17T12:45:00Z",
            "history": ["nim-843"], "forecast": expectations(KEY, AT),
            "actual": {"id": "nim-843", "value": "110.0000", "fx": None},
            "delta": "10.0000", "surprise_bp": "1000",
        })

    def test_empty_coverage(self):
        card = comparison("OAK/FY26/margin", AT)
        self.assertEqual(card["status"], "pending")
        self.assertEqual(card["forecast"]["status"], "empty")
        self.assertEqual(card["currency"], "-")

    def test_web_card(self):
        url = f"/cards/{KEY}/"
        self.assertEqual(self.client.get(url, {"at": AT}).json(), comparison(KEY, AT))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_download(self):
        result = publish("morning", [KEY], AT)
        self.assertEqual(result, {
            "board": "morning", "number": 1, "as_of": AT,
            "rows": [comparison(KEY, AT)], "changed": [KEY], "removed": [],
        })
        self.assertEqual(Edition.objects.get().manifest, result)
        response = self.client.get("/archive/morning/1.csv")
        self.assertEqual(response.status_code, 200)
        rows = list(csv.DictReader(StringIO(response.content.decode())))
        self.assertEqual(rows[0]["median"], "100.0000")
        self.assertEqual(rows[0]["actual_id"], "nim-843")
        self.assertEqual(self.client.get("/archive/morning/2.csv").status_code, 404)
