"""Independent end-to-end assertions against the embedded reader's public boundaries."""

import csv
import json
from io import StringIO
from pathlib import Path

from django.db import connection, transaction
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

import pilotapp
from pilotapp.boards import publish
from pilotapp.consensus import expectations
from pilotapp.feeds import Rejected, ingest
from pilotapp.models import Edition, Packet
from pilotapp.outcomes import comparison

KEY = "NIM/FY27Q1/sales"
EPS = "NIM/FY27Q1/eps"
MARGIN = "NIM/FY27Q1/margin"
OTHER = "OAK/FY26Q2/sales"
OBS = "2026-04-04T16:00:00Z"
CUT = "2026-04-10T12:00:00Z"
LOCK = "2026-04-12T12:00:00Z"
LATER = "2026-04-16T12:00:00Z"
AFTER = "2026-04-20T12:00:00Z"


def estimate(token, source="reed", amount="100", seq=1, when=OBS, **extra):
    packet = {
        "id": token, "kind": "estimate", "source": source,
        "ticker": "NIM", "period": "FY27Q1", "metric": "sales",
        "state": "live", "seq": seq, "amount": amount, "currency": "USD",
        "unit": "m", "published": when, "received": when,
    }
    packet.update(extra)
    if packet["state"] == "withdrawn":
        for name in ("amount", "unit", "currency"):
            packet.pop(name, None)
    return packet


def actual(token, amount="105", seq=1, when=LOCK, **extra):
    return estimate(token, "issuer", amount, seq, when, kind="actual", **extra)


def fix(token, day="2026-04-04", factor="1.25", seq=1, when=OBS, **extra):
    packet = {
        "id": token, "kind": "fix", "source": "close",
        "base": "EUR", "quote": "USD", "day": day, "factor": factor,
        "seq": seq, "published": when, "received": when,
    }
    packet.update(extra)
    return packet


def member(desk, source, token, amount, fx=None):
    return {"desk": desk, "source": source, "id": token, "value": amount, "fx": fx}


def omission(token, why):
    return {"id": token, "reason": why}


def ids(sheet):
    return [entry["id"] for entry in sheet["contributors"]]


class Desk(TestCase):
    def accept(self, *packets):
        try:
            return ingest(list(packets))
        except Rejected as exc:
            self.fail(f"Rejected valid packets: {exc}")


class Stage1Feed(Desk):
    def test_masters_qualify_annual_and_quarter_endings(self):
        values = [
            estimate("annual", period="Y/2026-01-03"),
            estimate("qtr", period="Q/2026-01-03"),
            estimate("annual2", period="25Y", seq=2),
            estimate("near", period="2026-04-04"),
        ]
        self.assertEqual(self.accept(*values), {"inserted": 4, "replayed": 0})
        self.assertEqual(dict(Packet.objects.values_list("token", "bucket")), {
            "annual": "FY26", "qtr": "FY26Q4", "annual2": "FY26", "near": "FY27Q1",
        })
        self.assertEqual(Packet.objects.get(pk="annual").wire, values[0])

    def test_ambiguous_date_aborts_even_a_valid_preceding_write(self):
        with self.assertRaises(Rejected):
            ingest([fix("fx"), estimate("collision", ticker="RIV", period="2026-06-30")])
        self.assertFalse(Packet.objects.exists())

    def test_source_and_calendar_scope_survive_reordered_replay(self):
        values = [estimate(code, ticker=code, period="26A", seq=12)
                  for code in ("ASH", "RIV", "NIM", "OAK")]
        result = self.accept(*values, actual("annual", period="25Y"),
                             dict(reversed(list(values[1].items()))), values[1])
        self.assertEqual(result, {"inserted": 5, "replayed": 2})
        self.assertEqual(dict(Packet.objects.values_list("token", "bucket")), {
            "ASH": "FY26Q1", "RIV": "FY26Q3", "NIM": "FY27Q1",
            "OAK": "FY26Q2", "annual": "FY26",
        })
        self.assertEqual(self.accept(*reversed(values)), {"inserted": 0, "replayed": 4})

    def test_global_id_reuse_does_not_partially_apply(self):
        original = estimate("fixed")
        self.accept(original)
        for altered in [dict(original, period="26A"), dict(original, amount="100.00"),
                        dict(original, received="2026-04-04T18:00:00+02:00"),
                        fix("fixed"), actual("fixed")]:
            with self.assertRaises(Rejected):
                ingest([estimate("seen", "ridge"), altered])
            self.assertEqual([original], list(Packet.objects.values_list("wire", flat=True)))

    def test_slot_conflicts_with_new_ids_across_all_channels(self):
        attempts = [
            (estimate("one"), estimate("two", period="26A")),
            (actual("x"), actual("y", period="2026-04-04")),
            (fix("first"), fix("second", factor="7.1")),
        ]
        for original, changed in attempts:
            self.accept(original)
            with self.assertRaises(Rejected):
                ingest([original, changed])
            self.assertEqual(Packet.objects.get(pk=original["id"]).wire, original)
            self.assertFalse(Packet.objects.filter(pk=changed["id"]).exists())

    def test_atomicity_for_bad_units_clocks_and_channel_payloads(self):
        bad = [
            estimate("bad", currency="JPY"), estimate("bad", metric="margin", unit="pct"),
            estimate("bad", currency="-"), estimate("bad", seq=True),
            estimate("bad", amount="1e-3"), estimate("bad", amount=2.5),
            estimate("bad", period="26Y", ticker="NIM", hold="08:52:00"),
            actual("bad", unit="bp"), fix("bad", day="2026-02-29"),
            fix("bad", factor="0"), dict(estimate("bad", state="withdrawn"), amount="0"),
        ]
        for packet in bad:
            with self.assertRaises(Rejected):
                ingest([estimate("ok", "leaf"), packet])
            self.assertFalse(Packet.objects.exists())

    def test_same_batch_conflict_and_outer_rollback(self):
        with self.assertRaises(Rejected):
            ingest([estimate("A"), estimate("B", "jet"), estimate("A", amount="-4")])
        self.assertFalse(Packet.objects.exists())
        with transaction.atomic():
            self.accept(estimate("v", seq=5), estimate("u", seq=2), estimate("w", seq=1))
            self.assertEqual(Packet.objects.count(), 3)
            transaction.set_rollback(True)
        self.assertFalse(Packet.objects.exists())
        self.assertEqual(self.accept(), {"inserted": 0, "replayed": 0})


class Stage2Workbook(Desk):
    def test_all_visibility_clocks_and_offsets(self):
        future = "2026-04-10T08:00:00.000001-04:00"
        self.accept(
            estimate("published", "jet", when=future, received=OBS),
            estimate("held", "reed", hold=future),
            estimate("late", "snow", received=future),
            estimate("exact", "ridge", when=CUT, received=OBS),
        )
        self.assertEqual(expectations(KEY, CUT), {
            "status": "thin", "median": None, "low": None, "high": None,
            "contributors": [member("Ridge", "ridge", "exact", "100.0000")],
            "excluded": [],
        })
        self.assertEqual(ids(expectations(KEY, future)), ["published", "held", "exact", "late"])

    def test_sequence_beats_publication_and_does_not_resurrect(self):
        self.accept(
            estimate("withdrawn", seq=8, state="withdrawn"),
            estimate("newerclock", seq=4, when=CUT),
            estimate("rise", "jet", amount="18", seq=3, received=LATER),
            estimate("early", "jet", amount="9", seq=2),
            estimate("base", "snow", amount="11"),
        )
        sheet = expectations(KEY, CUT)
        self.assertEqual(sheet["median"], "10.0000")
        self.assertEqual(sheet["excluded"], [
            omission("newerclock", "superseded"), omission("withdrawn", "withdrawn"),
        ])
        later = expectations(KEY, LATER)
        self.assertEqual(ids(later), ["rise", "base"])
        self.assertEqual(later["excluded"][0], omission("early", "superseded"))

    def test_affiliation_changes_at_the_cut_and_breaks_ties_by_original_id(self):
        when = "2026-03-31T08:00:00Z"
        self.accept(
            estimate("A", "ridge", "120", when=when),
            estimate("Z", "leaf", "20", when=when),
            estimate("middle", "reed", "100", when=when),
        )
        before = expectations(KEY, "2026-04-01T09:29:59.999999Z")
        after = expectations(KEY, "2026-04-01T09:30:00Z")
        self.assertEqual(ids(before), ["Z", "middle", "A"])
        self.assertEqual(before["median"], "100.0000")
        self.assertEqual(after["contributors"], [
            member("Reed", "reed", "middle", "100.0000"),
            member("Ridge", "leaf", "Z", "20.0000"),
        ])
        self.assertEqual(after["excluded"], [omission("A", "affiliate")])
        self.assertEqual(after["median"], "60.0000")

    def test_desk_winner_can_suppress_an_eligible_affiliate(self):
        self.accept(
            estimate("new", "snow", when="2026-06-13T01:00:00Z", state="withdrawn"),
            estimate("old", "jet", when="2026-06-10T08:25:00Z"),
            estimate("older", "jet", when="2026-06-12T08:25:00Z", seq=2),
        )
        result = expectations(KEY, "2026-06-15T12:00:00Z")
        self.assertEqual(result["status"], "empty")
        self.assertEqual(result["excluded"], [
            omission("new", "withdrawn"), omission("old", "superseded"),
            omission("older", "affiliate"),
        ])

    def test_metric_lifetime_and_reason_priority(self):
        cases = [
            (KEY, "sales", "m", "USD", "2026-02-24T12:00:00Z"),
            (MARGIN, "margin", "pct", "-", "2026-03-11T12:00:00Z"),
            (EPS, "eps", "unit", "USD", "2026-03-20T12:00:00Z"),
        ]
        for key, metric, unit, currency, start in cases:
            parameters = dict(metric=metric, unit=unit, currency=currency,
                              when=start, received=CUT)
            self.accept(estimate(metric, **parameters),
                        estimate(metric+"w", "jet", state="withdrawn", **parameters))
            self.assertEqual(ids(expectations(key, CUT)), [metric])
            later = expectations(key, "2026-04-10T12:00:00.000001Z")
            self.assertEqual(later["excluded"], [
                omission(metric, "stale"), omission(metric+"w", "withdrawn"),
            ])

    def test_direct_fx_day_window_and_clocks_on_history(self):
        self.accept(
            estimate("euro", amount="80000", unit="k", currency="EUR",
                     when="2026-04-05T01:00:00+10:00"),
            estimate("cad", "jet", currency="CAD"),
            estimate("pound", "ridge", currency="GBP"),
            estimate("local", "snow", "100000000", unit="unit"),
            fix("future", day="2026-04-05", factor="2", when=CUT),
            fix("inverse", base="USD", quote="CAD", factor="0.73"),
            fix("tooOld", base="GBP", day="2026-03-31"),
            fix("edge", day="2026-04-01", factor="1.1"),
            fix("updated", day="2026-04-01", seq=2, factor="1.2", received=LATER),
            fix("newDay", day="2026-04-02", factor="1.3", hold=AFTER),
        )
        sheet = expectations(KEY, CUT)
        self.assertEqual(sheet["median"], "94.0000")
        self.assertEqual(sheet["contributors"], [
            member("Reed", "reed", "euro", "88.0000", "edge"),
            member("Snow", "snow", "local", "100.0000"),
        ])
        self.assertEqual(sheet["excluded"], [
            omission("cad", "unpriced"), omission("pound", "unpriced"),
        ])
        self.assertEqual(expectations(KEY, LATER)["median"], "98.0000")
        self.assertEqual(expectations(KEY, AFTER)["median"], "102.0000")

    def test_foreign_replacement_cannot_fall_back_to_a_native_estimate(self):
        self.accept(estimate("v1"), estimate("v2", seq=2, currency="CAD"))
        sheet = expectations(KEY, CUT)
        self.assertEqual(sheet["status"], "empty")
        self.assertEqual(sheet["excluded"], [
            omission("v1", "superseded"), omission("v2", "unpriced"),
        ])

    def test_median_precedes_display_rounding_and_preserves_repeated_values(self):
        self.accept(
            estimate("top", "jet", "490"),
            estimate("bottom", "snow", "-2"),
            estimate("a", "ridge", "2.34565"),
            estimate("b", "reed", "2.34566"),
        )
        sheet = expectations(KEY, CUT)
        self.assertEqual(sheet["median"], "2.3457")
        self.assertEqual(sheet["low"], "-2.0000")
        self.assertEqual(sheet["high"], "490.0000")
        self.assertEqual(sheet["contributors"][2]["value"], "2.3456")
        self.accept(estimate("c", "reed", "2.34565", seq=2))
        self.assertEqual(expectations(KEY, CUT)["median"], "2.3456")
        self.assertEqual(len(expectations(KEY, CUT)["contributors"]), 4)

    def test_currency_and_dimensions_are_issuer_specific(self):
        same = dict(ticker="RIV", period="26A", metric="eps")
        self.accept(
            estimate("other"), estimate("east", "reed", "400", unit="cent", currency="CAD", **same),
            estimate("west", "jet", "2", unit="unit", currency="USD", **same),
            fix("wrong"), fix("right", base="USD", quote="CAD", factor="1.35"),
        )
        sheet = expectations("RIV/FY26Q3/eps", CUT)
        self.assertEqual(sheet["median"], "3.3500")
        self.assertEqual(sheet["contributors"][0]["fx"], "right")
        for key in ("RIV/26A/eps", "NIM/FY27Q9/eps", "OAK/FY26/bogus"):
            with self.assertRaises(ValueError):
                expectations(key, CUT)



class Stage3Earnings(Desk):
    def test_release_uses_embargo_and_strict_analyst_boundaries(self):
        self.accept(
            estimate("known", "reed", "60"),
            estimate("oldfx", "ridge", "100", currency="EUR"),
            estimate("new", "reed", "80", seq=2, when=CUT,
                     received="2026-04-12T11:59:59.999999Z"),
            estimate("held", "jet", "250", hold=LOCK),
            estimate("filed", "snow", "300", when=LOCK, received=OBS),
            estimate("receipt", "reed", "400", seq=3, received=LOCK),
            fix("prior", factor="1.2"), fix("updated", factor="1.4", seq=2, received=LOCK),
            actual("original", when=CUT, hold=LOCK, received=LATER),
        )
        self.assertEqual(comparison(KEY, LOCK)["status"], "pending")
        card = comparison(KEY, LATER)
        self.assertEqual(card, {
            "key": KEY, "as_of": LATER, "currency": "USD", "status": "beat",
            "first": "original", "locked_at": LOCK, "history": ["original"],
            "forecast": {
                "status": "ready", "median": "100.0000",
                "low": "80.0000", "high": "120.0000",
                "contributors": [
                    member("Reed", "reed", "new", "80.0000"),
                    member("Ridge", "ridge", "oldfx", "120.0000", "prior"),
                ],
                "excluded": [omission("known", "superseded")],
            },
            "actual": {"id": "original", "value": "105.0000", "fx": None},
            "delta": "5.0000", "surprise_bp": "500",
        })
        self.assertEqual(expectations(KEY, LATER)["median"], "275.0000")

    def test_desk_transfer_at_first_release_does_not_change_frozen_votes(self):
        before = "2026-03-31T12:00:00Z"
        release = "2026-04-01T09:30:00Z"
        self.accept(
            estimate("old", "ridge", "40", when=before),
            estimate("new", "leaf", "50", when=before),
            actual("first", "45", when=release),
        )
        card = comparison(KEY, release)
        self.assertEqual(card["status"], "met")
        self.assertEqual(card["forecast"]["median"], "45.0000")
        self.assertEqual(expectations(KEY, release)["status"], "thin")

    def test_missing_origin_withdrawal_and_reinstatement(self):
        self.accept(
            estimate("r", amount="10"), estimate("s", "snow", "12"),
            estimate("t", "snow", "21", seq=2, received=LATER),
            actual("withdraw", seq=3, when=LOCK, state="withdrawn"),
            actual("reinstate", "11", seq=5, when=LOCK, hold=AFTER),
            actual("first", "80", seq=1, when=CUT, received=LATER),
        )
        incomplete = comparison(KEY, LOCK)
        self.assertEqual(incomplete["status"], "incomplete")
        self.assertIsNone(incomplete["first"])
        self.assertIsNone(incomplete["locked_at"])
        self.assertIsNone(incomplete["actual"])
        self.assertEqual(incomplete["history"], ["withdraw"])
        removed = comparison(KEY, LATER)
        self.assertEqual(removed["status"], "withdrawn")
        self.assertIsNone(removed["delta"])
        self.assertIsNone(removed["actual"])
        self.assertEqual(removed["first"], "first")
        final = comparison(KEY, AFTER)
        self.assertEqual(final["status"], "met")
        self.assertEqual(final["locked_at"], CUT)
        self.assertEqual(final["history"], ["first", "withdraw", "reinstate"])
        self.assertEqual(final["forecast"]["median"], "11.0000")
        self.assertEqual(expectations(KEY, AFTER)["median"], "15.5000")

    def test_later_sequence_with_earlier_publication_wins_on_web_and_python(self):
        self.accept(
            estimate("a", amount="20"), estimate("b", "jet", "30"),
            actual("higher", "22", seq=4, when=CUT, received=LATER),
            actual("one", "27"), actual("lower", "26", seq=2, when=AFTER),
        )
        url = f"/cards/{KEY}/"
        with CaptureQueriesContext(connection) as seen:
            result = self.client.get(url, {"at": "2026-04-20T14:00:00+02:00"}).json()
        self.assertFalse([q for q in seen if q["sql"].startswith(("INSERT", "UPDATE", "DELETE"))])
        self.assertEqual(result["history"], ["one", "lower", "higher"])
        self.assertEqual(result["surprise_bp"], "-1200")
        self.assertEqual(result["status"], "miss")
        self.assertEqual(result["locked_at"], LOCK)
        self.assertEqual(result, comparison(KEY, AFTER))
        self.assertEqual(self.client.get(url, {"at": "2026-02-30"}).status_code, 404)
        self.assertEqual(self.client.get(url.replace("FY27Q1", "26A"), {"at": CUT}).status_code, 404)

    def test_loss_sign_and_cent_units(self):
        unit = dict(metric="eps", unit="cent")
        self.accept(
            estimate("losing", amount="-160", **unit),
            estimate("worse", "jet", "-240", **unit),
            actual("actual", "-1.50", unit="unit", metric="eps"),
        )
        card = comparison(EPS, AFTER)
        self.assertEqual(card["delta"], "0.5000")
        self.assertEqual(card["status"], "beat")
        self.assertEqual(card["surprise_bp"], "2500")

    def test_zero_baseline_and_margin_surprises(self):
        self.accept(
            estimate("native", amount="-6"), estimate("native2", "jet", "6"),
            actual("zero", "-1"),
            estimate("ratio", metric="margin", amount="-0.01", unit="ratio", currency="-"),
            estimate("bps", "jet", "100", metric="margin", unit="bp", currency="-"),
            actual("pts", "1.125", metric="margin", unit="pct", currency="-"),
        )
        card = comparison(KEY, LOCK)
        self.assertEqual(card["status"], "miss")
        self.assertIsNone(card["surprise_bp"])
        points = comparison(MARGIN, LOCK)
        self.assertEqual(points["delta"], "1.1250")
        self.assertEqual(points["surprise_bp"], "112")
        self.assertEqual(points["currency"], "-")

    def test_variance_uses_unrounded_middle_even_when_displayed_values_tie(self):
        self.accept(estimate("a", amount="0.000019"),
                    estimate("b", "jet", "0.000021"), actual("printed", "0.000015"))
        card = comparison(KEY, LOCK)
        self.assertEqual(card["forecast"]["median"], "0.0000")
        self.assertEqual(card["actual"]["value"], "0.0000")
        self.assertEqual(card["delta"], "0.0000")
        self.assertEqual(card["status"], "miss")
        self.assertEqual(card["surprise_bp"], "-2500")

    def test_missing_foreign_price_precedes_thin_sheet(self):
        self.accept(estimate("single"), actual("file", "50", currency="GBP"),
                    fix("priced", day="2026-04-12", base="GBP", when=LATER))
        early = comparison(KEY, LOCK)
        self.assertEqual(early["status"], "unpriced")
        self.assertEqual(early["actual"], {"id": "file", "value": None, "fx": None})
        later = comparison(KEY, LATER)
        self.assertEqual(later["status"], "thin")
        self.assertEqual(later["actual"], {"id": "file", "value": "62.5000", "fx": "priced"})
        self.assertIsNone(later["delta"])
        self.assertIsNone(later["surprise_bp"])



class Stage4Publication(Desk):
    def test_restated_actual_uses_original_publication_day_and_current_fix_vintage(self):
        self.accept(
            estimate("native", amount="105"), estimate("euro", "jet", "100", currency="EUR"),
            fix("own", factor="1.1"), fix("lateDesk", seq=2, factor="1.9", received=LATER),
            actual("first", when="2026-04-11T01:00:00+05:00", hold=LOCK),
            actual("second", "100", seq=2, when=LATER, currency="CAD"),
            fix("originalDay", day="2026-04-10", base="CAD", factor="0.8", when=CUT),
            fix("holdDay", day="2026-04-12", base="CAD", factor="0.9", when=LOCK),
            fix("refiledDay", day="2026-04-16", base="CAD", factor="1.0", when=LATER),
            fix("restated", day="2026-04-10", base="CAD", factor="0.7", when=AFTER, seq=2),
        )
        before = comparison(KEY, LATER)
        after = comparison(KEY, AFTER)
        self.assertEqual(before["actual"], {"id": "second", "value": "80.0000", "fx": "originalDay"})
        self.assertEqual(after["actual"], {"id": "second", "value": "70.0000", "fx": "restated"})
        self.assertEqual(before["forecast"], after["forecast"])
        self.assertEqual(after["forecast"]["median"], "107.5000")
        self.assertEqual(after["delta"], "-37.5000")
        published = publish("results", [KEY], AFTER)
        self.assertEqual(published["rows"], [after])

    def test_immutable_replay_even_after_backfill_and_an_intervening_edition(self):
        self.accept(estimate("e"), estimate("b", "ridge", "102"), actual("original"))
        issued = publish("am", [KEY], LOCK)
        original_bytes = self.client.get("/archive/am/1.csv").content
        self.accept(estimate("backfill", seq=2, amount="108", received=CUT))
        corrected = publish("am", [KEY], LATER)
        self.assertEqual(corrected["number"], 2)
        self.assertEqual(corrected["changed"], [KEY])
        self.assertEqual(corrected["rows"][0]["forecast"]["median"], "105.0000")
        self.assertEqual(issued["rows"][0]["forecast"]["median"], "101.0000")
        replay = publish("am", [KEY, KEY], "2026-04-12T07:00:00-05:00")
        self.assertEqual(replay, issued)
        self.assertEqual(Edition.objects.filter(board="am").count(), 2)
        self.assertEqual(self.client.get("/archive/am/1.csv").content, original_bytes)
        self.assertNotEqual(self.client.get("/archive/am/2.csv").content, original_bytes)

    def test_sort_deduplicate_remove_and_reinstate_per_board(self):
        original = publish("left", [OTHER, KEY, MARGIN, KEY], CUT)
        selected = sorted([KEY, OTHER, MARGIN])
        self.assertEqual(original["changed"], selected)
        self.assertEqual([row["key"] for row in original["rows"]], selected)
        self.assertEqual(publish("left", selected, CUT), original)
        self.assertEqual(publish("right", [OTHER], CUT)["number"], 1)
        shrunk = publish("left", [MARGIN], LOCK)
        self.assertEqual(shrunk["removed"], sorted([OTHER, KEY]))
        self.assertEqual(shrunk["changed"], [])
        empty = publish("left", [], LATER)
        self.assertEqual(empty["removed"], [MARGIN])
        self.assertEqual(empty["rows"], [])
        restored = publish("left", [OTHER], AFTER)
        self.assertEqual(restored["number"], 4)
        self.assertEqual(restored["changed"], [OTHER])
        self.assertEqual(restored["removed"], [])
        self.assertEqual(Edition.objects.get(board="left", number=3).manifest, empty)
        self.assertEqual(Edition.objects.filter(board="right").count(), 1)

    def test_changed_is_sensitive_to_provenance_and_exclusions_only(self):
        self.accept(
            estimate("native", "ridge", "100"),
            estimate("euro", "reed", "80", currency="EUR"),
            fix("start"), fix("same", seq=2, received=LOCK),
            estimate("void", "jet", state="withdrawn", received=LATER),
        )
        cuts = [publish("am", [KEY], at) for at in (CUT, LOCK, LATER, AFTER)]
        self.assertEqual([item["changed"] for item in cuts], [[KEY], [KEY], [KEY], []])
        self.assertEqual([item["number"] for item in cuts], [1, 2, 3, 4])
        self.assertEqual({item["rows"][0]["forecast"]["median"] for item in cuts}, {"100.0000"})
        self.assertEqual(cuts[1]["rows"][0]["forecast"]["contributors"][0]["fx"], "same")
        self.assertEqual(cuts[2]["rows"][0]["forecast"]["excluded"], [omission("void", "withdrawn")])

    def test_conflicts_never_replace_an_issued_report_or_consume_a_number(self):
        original = publish("eve", [KEY], LOCK)
        for keys, at in [([EPS], LOCK), ([KEY], CUT), ([KEY, "NIM/26A/eps"], LATER)]:
            with self.assertRaises(ValueError):
                publish("eve", keys, at)
            self.assertEqual(Edition.objects.get(board="eve").manifest, original)
        with transaction.atomic():
            publish("eve", [KEY], LATER)
            transaction.set_rollback(True)
        self.assertEqual(publish("eve", [KEY], AFTER)["number"], 2)
        self.assertEqual(publish("eve", [KEY], LOCK), original)

    def test_archive_bytes_and_embedded_evidence_are_reproducible(self):
        self.accept(
            estimate("a", amount="90"), estimate("b", "jet", "110"),
            estimate("old", seq=2, state="withdrawn", received=AFTER),
            actual("file", "101"), actual("reissue", "88", seq=2, when=LATER),
        )
        publish("news", [OTHER, KEY], LATER)
        url = "/archive/news/1.csv"
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(sum(q["sql"].upper().startswith("SELECT") for q in queries), 2)
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="news-1.csv"')
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        content = response.content
        self.assertEqual(content.count(b"\r\n"), 3)
        rows = list(csv.reader(StringIO(content.decode("utf-8"), newline="")))
        self.assertEqual(rows[0], [
            "key", "as_of", "currency", "status", "first", "locked_at", "history",
            "actual_id", "actual", "actual_fx", "median", "delta", "surprise_bp",
            "contributors", "excluded",
        ])
        members = [member("Jet", "jet", "b", "110.0000"), member("Reed", "reed", "a", "90.0000")]
        self.assertEqual(rows[1], [
            KEY, LATER, "USD", "miss", "file", LOCK, '["file","reissue"]',
            "reissue", "88.0000", "", "100.0000", "-12.0000", "-1200",
            json.dumps(members, sort_keys=True, separators=(",", ":")), "[]",
        ])
        self.assertEqual(rows[2], [
            OTHER, LATER, "GBP", "pending", "", "", "[]", "", "", "", "", "", "", "[]", "[]",
        ])
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.get("/archive/news/2.csv").status_code, 404)

    def test_full_watchlist_scales_with_cells_and_preserves_keys(self):
        calendar = (
            ("NIM", "USD", ("FY26Q3", "FY26Q4", "FY26", "FY27Q1")),
            ("OAK", "GBP", ("FY26Q1", "FY26Q2", "FY26Q3", "FY26Q4")),
            ("RIV", "CAD", ("FY26Q1", "FY26Q2", "FY26Q3", "FY26Q4")),
            ("ASH", "EUR", ("FY25Q4", "FY25", "FY26Q1", "FY26Q2")),
        )
        keys = []
        packets = []
        for ticker, native, periods in calendar:
            for period in periods:
                for metric, unit in [("margin", "pct"), ("sales", "m"), ("eps", "unit")]:
                    keys.append(f"{ticker}/{period}/{metric}")
                    fields = dict(ticker=ticker, period=period, metric=metric, unit=unit,
                                  currency="-" if metric == "margin" else native)
                    index = len(keys)
                    packets.extend([
                        estimate(f"reed{index}", "reed", str(index), **fields),
                        estimate(f"jet{index}", "jet", str(index+2), **fields),
                        actual(f"filing{index}", str(index+1), **fields),
                    ])
        self.accept(*reversed(packets))
        with CaptureQueriesContext(connection) as queries:
            edition = publish("all", keys, LOCK)
        selects = [q["sql"] for q in queries if q["sql"].upper().startswith("SELECT")]
        self.assertLessEqual(len(selects), 8)
        self.assertEqual(len(edition["rows"]), 48)
        self.assertEqual(edition["changed"], sorted(keys))
        for row in edition["rows"]:
            i = keys.index(row["key"]) + 1
            self.assertEqual(row["status"], "met")
            self.assertEqual(row["forecast"]["median"], f"{i+1}.0000")
            self.assertEqual(row["actual"]["id"], f"filing{i}")

    def test_overnight_repair_changes_reconstruction_but_retains_distributed_copy(self):
        archive = Path(pilotapp.__file__).parent / "data"
        def load(name):
            with (archive / name).open(encoding="utf-8") as stream:
                return [json.loads(line) for line in stream]

        morning = "2026-04-17T14:00:00Z"
        self.accept(*load("opening.jsonl"))
        first = publish("ops", [KEY], morning)
        self.assertEqual(first["rows"][0]["forecast"]["median"], "100.0000")
        repair = load("repair.jsonl")
        self.assertEqual(self.accept(*repair), {"inserted": 3, "replayed": 1})
        self.assertEqual(self.accept(*reversed(repair)), {"inserted": 0, "replayed": 4})
        self.assertEqual(publish("ops", [KEY], morning), first)
        self.assertEqual(comparison(KEY, morning)["forecast"]["median"], "100.7500")
        self.assertEqual(expectations(KEY, AFTER)["median"], "101.2500")
        next_copy = publish("ops", [KEY], AFTER)
        self.assertEqual(next_copy["number"], 2)
        row = next_copy["rows"][0]
        self.assertEqual(row["history"], ["nim-843", "nim-979"])
        self.assertEqual(row["forecast"]["median"], "100.7500")
        self.assertEqual(row["actual"]["value"], "98.0000")
        self.assertEqual(row["status"], "miss")
        self.assertEqual(row["delta"], "-2.7500")
        self.assertEqual(row["surprise_bp"], "-273")
        self.assertEqual(ids(row["forecast"]), ["nim-627", "nim-529"])
