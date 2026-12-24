import csv
from datetime import datetime, timezone
from io import StringIO

from django.test import TestCase

from .models import Sale, Store, Tag


class SalesReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        store = Store.objects.create(name="Central", zone="UTC")
        cls.path = f"/stores/{store.pk}/sales/2025-06-09/"
        sold_at = datetime(2025, 6, 9, 12, 30, tzinfo=timezone.utc)
        sale = Sale.objects.create(
            store=store, reference="R-100", sold_at=sold_at, gross_cents=1725
        )
        sale.tags.add(Tag.objects.create(name="pickup"))
        sale.refunds.create(created_at=sold_at, amount_cents=275, posted=True)
        cls.receipt = {
            "id": sale.pk,
            "reference": "R-100",
            "sold_at": "2025-06-09T12:30:00+00:00",
            "gross_cents": 1725,
            "refund_cents": 275,
            "net_cents": 1450,
            "tag_count": 1,
        }

    def test_summary(self):
        response = self.client.get(self.path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "count": 1,
                "gross_cents": 1725,
                "refund_cents": 275,
                "net_cents": 1450,
                "tag_count": 1,
            },
        )

    def test_filtered_detail(self):
        response = self.client.get(self.path + "detail/", {"tag": "pickup"})
        self.assertEqual(
            response.json(), {"page": 1, "count": 1, "rows": [self.receipt]}
        )
        response = self.client.get(self.path + "detail/", {"tag": "delivery"})
        self.assertEqual(response.json(), {"page": 1, "count": 0, "rows": []})

    def test_download(self):
        response = self.client.get(self.path + "report.csv")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Disposition"], 'attachment; filename="sales-2025-06-09.csv"'
        )
        data = b"".join(response) if response.streaming else response.content
        rows = list(csv.reader(StringIO(data.decode("utf-8"), newline="")))
        self.assertEqual(
            rows, [list(self.receipt), list(map(str, self.receipt.values()))]
        )

    def test_unavailable_reports(self):
        for path in (
            self.path + "detail/?page=0",
            self.path + "detail/?page=2",
            self.path + "detail/?page=abc",
            self.path.replace("2025-06-09", "2025-06-31"),
            "/stores/99999/sales/2025-06-09/report.csv",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_get_only(self):
        for suffix in ("", "detail/", "report.csv"):
            with self.subTest(suffix=suffix):
                self.assertEqual(self.client.post(self.path + suffix).status_code, 405)
