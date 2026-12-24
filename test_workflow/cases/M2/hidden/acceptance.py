import csv
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from io import StringIO
from math import ceil
from time import perf_counter_ns
from zoneinfo import ZoneInfo

from django.db import connection
from django.test import TestCase
from django.utils import timezone as django_timezone

from pilotapp.models import Refund, Sale, Store, Tag

HEADER = [
    "id",
    "reference",
    "sold_at",
    "gross_cents",
    "refund_cents",
    "net_cents",
    "tag_count",
]
PAGE_SIZE = 25
SQL_LIMIT = 6


def utc(stamp):
    return datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class Entry:
    store_id: int
    instant: datetime
    cents: int = 1299
    tags: tuple = ()
    posted: tuple = ()
    pending: tuple = ()
    paid: bool = True
    reference: str = "Online"


def ledger(entries, store, day, tag, order):
    zone = ZoneInfo(store.zone)
    matches = [
        (pk, sale)
        for pk, sale in entries.items()
        if sale.store_id == store.pk
        and sale.paid
        and sale.instant.astimezone(zone).date().isoformat() == day
        and (not tag or tag in sale.tags)
    ]
    matches.sort(key=lambda pair: pair[0])
    matches.sort(key=lambda pair: pair[1].instant, reverse=order != "oldest")
    rows = []
    for pk, sale in matches:
        returned = sum(sale.posted)
        rows.append(
            {
                "id": pk,
                "reference": sale.reference,
                "sold_at": sale.instant.astimezone(zone).isoformat(),
                "gross_cents": sale.cents,
                "refund_cents": returned,
                "net_cents": sale.cents - returned,
                "tag_count": len(sale.tags),
            }
        )
    summary = {"count": len(rows)}
    for key in ("gross_cents", "refund_cents", "net_cents", "tag_count"):
        summary[key] = sum(row[key] for row in rows)
    return summary, rows


class ReconciliationTests(TestCase):
    def setUp(self):
        self.store = Store.objects.create(name="East", zone="America/New_York")
        self.other = Store.objects.create(name="Hill", zone="Asia/Kathmandu")
        self.entries = {}

    def seed(self, entries):
        names = {name for entry in entries for name in entry.tags}
        tag_ids = {
            name: Tag.objects.get_or_create(name=name)[0].pk for name in sorted(names)
        }
        sales, refunds, links = [], [], []
        for entry in entries:
            pk = 1200 + len(self.entries) * 3
            self.entries[pk] = entry
            sales.append(
                Sale(
                    id=pk,
                    store_id=entry.store_id,
                    reference=entry.reference,
                    sold_at=entry.instant,
                    gross_cents=entry.cents,
                    paid=entry.paid,
                )
            )
            for tag in entry.tags:
                links.append(Sale.tags.through(sale_id=pk, tag_id=tag_ids[tag]))
            for posted, amounts in ((True, entry.posted), (False, entry.pending)):
                for i, amount in enumerate(amounts):
                    refunds.append(
                        Refund(
                            sale_id=pk,
                            amount_cents=amount,
                            posted=posted,
                            created_at=entry.instant + timedelta(days=i + 1),
                        )
                    )
        Sale.objects.bulk_create(sales)
        Sale.tags.through.objects.bulk_create(links)
        Refund.objects.bulk_create(refunds)

    def get_report(self, path, params, metric=None):
        statements = 0

        def count(execute, sql, args, many, context):
            nonlocal statements
            statements += 1
            return execute(sql, args, many, context)

        with connection.execute_wrapper(count):
            start = perf_counter_ns()
            response = self.client.get(path, params)
            body = b"".join(response) if response.streaming else response.content
            elapsed = perf_counter_ns() - start
        if metric:
            result = {
                "name": "m2_request",
                **metric,
                "sql_statements": statements,
                "elapsed_ns": elapsed,
                "body_bytes": len(body),
                "status_code": response.status_code,
            }
            print("METRIC " + json.dumps(result), flush=True)
        self.assertEqual(response.status_code, 200)
        with self.subTest(check="query budget"):
            self.assertLessEqual(statements, SQL_LIMIT, path)
        return response, body.decode("utf-8")

    def assert_json(self, path, params, expected, metric):
        response, text = self.get_report(path, params, metric)
        self.assertEqual(response["Content-Type"].split(";")[0], "application/json")
        actual = json.loads(text)
        self.assertEqual(actual, expected)
        objects = [actual, *actual.get("rows", [])]
        for item in objects:
            for key, value in item.items():
                if key not in {"reference", "sold_at", "rows"}:
                    self.assertIs(type(value), int, key)

    def assert_day(self, store, day, *, tag=None, order=None, profile=None, repeat=False):
        summary, rows = ledger(self.entries, store, day, tag, order)
        path = f"/stores/{store.pk}/sales/{day}/"
        params = {}
        if tag is not None:
            params["tag"] = tag
        if order:
            params["order"] = order

        def sample(surface):
            if profile is not None:
                return {"surface": surface, "sales": len(rows), **profile}

        with self.subTest(surface="summary", day=day, tag=tag):
            self.assert_json(path, params, summary, sample("summary"))

        page_count = max(1, ceil(len(rows) / PAGE_SIZE))
        pages = list(range(1, page_count + 1))
        if repeat:
            pages += list(reversed(pages))
        for page in pages:
            with self.subTest(surface="detail", day=day, tag=tag, order=order, page=page):
                offset = (page - 1) * PAGE_SIZE
                expected = {
                    "page": page,
                    "count": len(rows),
                    "rows": rows[offset : offset + PAGE_SIZE],
                }
                self.assert_json(
                    path + "detail/",
                    {**params, "page": page},
                    expected,
                    sample("detail") if page == 1 else None,
                )

        with self.subTest(surface="csv", day=day, tag=tag, order=order):
            response, text = self.get_report(
                path + "report.csv",
                {**params, "page": 2} if repeat else params,
                sample("csv"),
            )
            self.assertEqual(response["Content-Type"].split(";")[0], "text/csv")
            self.assertEqual(
                response["Content-Disposition"], f'attachment; filename="sales-{day}.csv"'
            )
            records = list(csv.reader(StringIO(text, newline=""), strict=True))
            self.assertEqual(records[0], HEADER)
            self.assertEqual(
                records[1:], [[str(row[key]) for key in HEADER] for row in rows]
            )

    def test_new_york_clock_changes(self):
        transitions = [
            (
                "2025-03-09",
                utc("2025-03-09 05:00"),
                utc("2025-03-10 04:00"),
                utc("2025-03-09 06:59:59.999999"),
                utc("2025-03-09 07:00"),
            ),
            (
                "2025-11-02",
                utc("2025-11-02 04:00"),
                utc("2025-11-03 05:00"),
                utc("2025-11-02 05:30"),
                utc("2025-11-02 06:30"),
            ),
        ]
        tick = timedelta(microseconds=1)
        for day, start, stop, before, after in transitions:
            times = (stop, before, start - tick, after, start, stop - tick)
            self.seed(
                [Entry(self.store.pk, t, cents=100 + i) for i, t in enumerate(times)]
            )
            with django_timezone.override("Asia/Tokyo"):
                self.assert_day(self.store, day)

    def test_fractional_offset_empty_days_and_store_isolation(self):
        midnight = utc("2025-02-28 18:15")
        self.seed(
            [
                Entry(self.other.pk, midnight - timedelta(microseconds=1)),
                Entry(self.other.pk, midnight),
                Entry(self.other.pk, midnight + timedelta(hours=23, minutes=59)),
                Entry(self.other.pk, midnight + timedelta(days=1)),
                Entry(self.store.pk, midnight + timedelta(hours=16), cents=500),
            ]
        )
        self.assert_day(self.other, "2025-03-01")
        self.assert_day(self.store, "2025-03-01")
        self.assert_day(self.other, "2025-03-03")
        self.assert_day(self.store, "2025-03-02")

    def test_equal_amounts_and_refunds(self):
        instant = utc("2025-06-02 15:00")
        east = self.store.pk
        self.seed(
            [
                Entry(
                    east,
                    instant,
                    tags=("Cafe", "pickup", "loyalty"),
                    posted=(101, 101),
                    pending=(303,),
                    reference='Hall, "du Nord"\nCafé 東京',
                ),
                Entry(east, instant, tags=("Cafe", "loyalty"), posted=(101,)),
                Entry(east, instant, posted=(1299,)),
                Entry(east, instant, tags=("cafe",), pending=(1299,)),
                Entry(east, instant, cents=0),
                Entry(east, instant, tags=("Cafe",), paid=False),
                Entry(self.other.pk, instant, tags=("Cafe",), posted=(99,)),
            ]
        )
        for tag in (None, "", "Cafe", "cafe", "missing"):
            self.assert_day(self.store, "2025-06-02", tag=tag)
        self.assert_day(self.store, "2025-06-03")

    def test_stable_pages_and_full_download(self):
        instant = utc("2025-07-04 16:00")
        self.seed(
            [
                Entry(
                    self.store.pk,
                    instant + timedelta(seconds=(i * 7) % 3),
                    cents=500 + (i % 11),
                    tags=("mail", "sale") if i % 3 else ("sale",),
                    posted=(25, 25) if i % 2 else (),
                    reference=f"R-{1000 - i}",
                )
                for i in range(83)
            ]
        )
        self.assert_day(self.store, "2025-07-04", order="newest", repeat=True)
        self.assert_day(self.store, "2025-07-04", order="oldest", repeat=True)
        self.assert_day(self.store, "2025-07-04", tag="mail", order="oldest")
        response = self.client.get(
            f"/stores/{self.store.pk}/sales/2025-07-04/detail/",
            {"tag": "mail", "page": 4},
        )
        self.assertEqual(response.status_code, 404)

    def test_query_growth(self):
        profiles = ((1, 1, 1), (2, 401, 1), (3, 401, 12))
        for day, size, fanout in profiles:
            instant = datetime(2025, 8, day, 14, tzinfo=timezone.utc)
            tags = tuple(f"aisle-{n}" for n in range(fanout))
            self.seed(
                [
                    Entry(
                        self.store.pk,
                        instant + timedelta(seconds=i),
                        cents=1000 + i,
                        tags=tags,
                        posted=(45, 55),
                    )
                    for i in range(size)
                ]
            )
        for day, size, fanout in profiles:
            with self.subTest(sales=size, tags_per_sale=fanout):
                self.assert_day(
                    self.store,
                    f"2025-08-{day:02d}",
                    profile={"tags_per_sale": fanout, "refunds_per_sale": 2},
                )

    def test_read_only_and_live_refund_status(self):
        instant = utc("2025-05-02 15:00")
        self.seed([Entry(self.store.pk, instant, tags=("mail",), pending=(125,))])
        models = (Store, Sale, Tag, Sale.tags.through, Refund)

        def snapshot():
            return [list(model.objects.order_by("pk").values_list()) for model in models]

        before = snapshot()
        self.assert_day(self.store, "2025-05-02")
        self.assertEqual(snapshot(), before)
        Refund.objects.update(posted=True)
        pk = next(iter(self.entries))
        self.entries[pk] = Entry(self.store.pk, instant, tags=("mail",), posted=(125,))
        before = snapshot()
        self.assert_day(self.store, "2025-05-02")
        self.assertEqual(snapshot(), before)
