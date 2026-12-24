"""Final integrated checks for the Nightjar reserve release."""
from itertools import permutations
from unittest.mock import patch

from django.db import DatabaseError, connection, transaction
from django.test import Client, TransactionTestCase
from django.test.utils import CaptureQueriesContext

from pilotapp import catalog, delivery, depot, dispatch
from pilotapp.models import Copy, Job, Lease, Packet, Pulse, Review, Studio


def file(receipt="i", name="X", rev=1, size=12, path="tile"):
    return {"receipt": receipt, "file": {"name": name, "revision": rev, "object": path, "bytes": size}}


def seal(receipt="s", **picks):
    return {"receipt": receipt, "seal": [
        {"name": name, "revision": rev} for name, rev in (picks or {"X": 1}).items()
    ]}


def row(code, number=0, state="ready", wake=None, received=0, stored=0, waiting=()):
    return dict(job=code, number=number, state=state, wake=wake, received=received,
                stored=stored, waiting=list(waiting))


def snapshot():
    return [list(model.objects.order_by("pk").values()) for model in (
        Studio, Job, Lease, Pulse, Packet, Copy, Review,
    )]


def fail_insert(model):
    def intercept(execute, sql, params, many, context):
        if sql.lstrip().upper().startswith("INSERT") and model._meta.db_table in sql:
            raise DatabaseError("replica stopped")
        return execute(sql, params, many, context)
    return connection.execute_wrapper(intercept)


class Station(TransactionTestCase):
    def setUp(self):
        depot.reset()
        self.addCleanup(depot.reset)
        self.studio = Studio.objects.create(slug="pier")
        self.other = Studio.objects.create(slug="sand")

    def plan(self, code="wind", **attrs):
        values = dict(studio=self.studio, submitted=1, frames=["X"], ttl=10)
        return Job.objects.create(code=code, **{**values, **attrs})

    def assign(self, job, at=4, machine="R", boot="v1", number=1):
        return Lease.objects.create(job=job, started=at, expires=at + job.ttl,
                                    machine=machine, boot=boot, number=number)

    def post(self, path, at, payload, status=200, machine="R", boot="v1",
             reader="lead", studio="pier"):
        response = Client().post(
            path.format(studio=studio), payload, content_type="application/json",
            HTTP_X_TICK=str(at), HTTP_X_MACHINE=machine, HTTP_X_BOOT=boot, HTTP_X_READER=reader,
        )
        self.assertEqual(response.status_code, status, (path, at, response.content))
        if status in (400, 409):
            self.assertEqual(response.json(), {"error": "invalid" if status == 400 else "refused"})
        return response.json()

    def claim(self, at, lanes=("gpu",), **kw):
        return self.post("/farm/{studio}/claim/", at, {"lanes": list(lanes)}, **kw)["assignment"]

    def pulse(self, at, job="wind", n=1, **kw):
        return self.post(f"/farm/{{studio}}/{job}/{n}/pulse/", at, {}, **kw)

    def send(self, at, data, job="wind", n=1, **kw):
        return self.post(f"/farm/{{studio}}/{job}/{n}/send/", at, data, **kw)

    def vote(self, at, value="pass", job="wind", n=1, **kw):
        return self.post(f"/desk/{{studio}}/{job}/{n}/review/", at, {"vote": value}, **kw)

    def sheet(self, at, studio="pier"):
        response = Client().get(f"/desk/{studio}/sheet/", HTTP_X_TICK=str(at))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {"rows", "as_of"})
        self.assertEqual(data["as_of"], at)
        return data["rows"]

    def finish(self, code="wind", at=6, **options):
        self.assign(self.plan(code, **options), at=at - 2, machine=code)
        self.send(at - 1, file(), job=code, machine=code)
        self.send(at, seal(), job=code, machine=code)

    def switch(self, at):
        self.studio.dual_at = at
        self.studio.save()


class Stage1Dispatch(Station):
    def test_reconnect_reads_existing_assignment_even_without_probe(self):
        self.plan()
        self.plan("other", priority=-1)
        first = self.claim(2)
        self.assertEqual(first, dict(job="wind", number=1, frames=["X"], expires=12))
        self.assertEqual(self.claim(3, lanes=[]), first)
        self.assertEqual(self.claim(4), first)
        self.assertIsNone(self.claim(5, boot="v2"))
        self.assertEqual(Lease.objects.count(), 1)

    def test_priority_age_code_and_missing_parent(self):
        self.plan("late", submitted=9, priority=5)
        self.plan("zulu", submitted=3, priority=5)
        self.plan("air", submitted=3, priority=5, lane="cpu")
        self.plan("first", submitted=0, priority=4)
        self.plan("fx", priority=100, lane="matte")
        self.plan("wait", parents=["none"], priority=99)
        self.plan("future", priority=8, submitted=11)
        for code in ["air", "zulu", "late", "first"]:
            self.assertEqual(self.claim(10, ["gpu", "cpu"], machine=code)["job"], code)
        self.assertIsNone(self.claim(10, machine="idle"))

    def test_expiry_inclusive_and_maintenance_studio_local(self):
        lease = self.assign(self.plan())
        foreign = self.assign(self.plan(studio=self.other))
        self.assertEqual(dispatch.sweep(self.studio, 14), 1)
        self.assertEqual(dispatch.sweep(self.studio, 19), 0)
        lease.refresh_from_db()
        foreign.refresh_from_db()
        self.assertEqual((lease.state, lease.ended), ("lost", 14))
        self.assertEqual(foreign.state, "running")

    def test_late_sweep_and_replacement_share_contract_deadline(self):
        lease = self.assign(self.plan(delay=3))
        self.assertIsNone(self.claim(16, machine="else"))
        lease.refresh_from_db()
        self.assertEqual((lease.state, lease.ended), ("lost", 14))
        self.assertEqual(self.claim(17, boot="v2"),
                         dict(job="wind", number=2, expires=27, frames=["X"]))
        self.pulse(18, status=409)

    def test_recover_machine_still_sweeps_other_lanes(self):
        self.assign(self.plan(ttl=30))
        delayed = self.assign(self.plan("tide", lane="cpu"), machine="T")
        self.assertIsNone(self.claim(20, boot="other"))
        delayed.refresh_from_db()
        self.assertEqual(delayed.ended, 14)

    def test_non_compounding_renewal_and_late_pulse(self):
        self.assign(self.plan())
        for tick in [6, 6, 15]:
            self.assertEqual(self.pulse(tick), {"expires": tick + 10})
        self.assertEqual(Pulse.objects.count(), 2)
        self.assertEqual(self.claim(16)["expires"], 25)
        before = snapshot()
        self.pulse(25, status=409)
        self.assertEqual(snapshot(), before)

    def test_machine_and_boot_boundaries(self):
        self.assign(self.plan())
        self.plan(studio=self.other)
        before = snapshot()
        self.pulse(6, boot="reboot", status=409)
        self.pulse(7, machine="mix", status=409)
        self.send(8, file(), studio="sand", status=409)
        self.assertEqual(snapshot(), before)
        self.assertEqual(self.claim(8, studio="sand")["job"], "wind")

    def test_failure_backoff_and_exhaustion(self):
        self.assign(self.plan(delay=4, max_runs=3))
        fault = {"receipt": "x", "fault": "disk"}
        self.send(5, fault)
        self.assertIsNone(self.claim(8))
        self.assertEqual(self.claim(9)["number"], 2)
        self.send(11, fault, n=2)
        self.assertIsNone(self.claim(18))
        self.assertEqual(self.claim(19)["number"], 3)
        self.send(21, fault, n=3)
        self.assertIsNone(self.claim(100))
        self.assertEqual(Lease.objects.count(), 3)

    def test_failed_claim_rolls_back_the_sweep(self):
        self.assign(self.plan(lane="cpu"))
        self.plan("next")
        before = snapshot()
        with self.assertRaises(DatabaseError), fail_insert(Lease):
            self.claim(30)
        self.assertEqual(snapshot(), before)
        self.assertEqual(self.claim(30)["job"], "next")
        self.assertEqual(Lease.objects.get(job__code="wind").ended, 14)


class Stage2Remote(Station):
    def test_flat_and_tunnel_normalize_to_same_body(self):
        self.assign(self.plan(frames=["X", "Y"]))
        self.send(4, dict(id="s", what="ok", take={"Y": 2, "X": 1}))
        self.send(5, dict(id="i", what="file", frame="X", version=1, path="tile", size=12))
        self.assertEqual(self.send(6, {**seal(X=1, Y=2), "trace": "other"}), {"result": "replay"})
        self.assertEqual(self.send(7, {**file(), "trace": "direct"}), {"result": "replay"})
        self.assertEqual(list(Packet.objects.order_by("at").values_list("at", "body")), [
            (4, {"seal": {"X": 1, "Y": 2}}), (5, {"file": file()["file"]}),
        ])
        self.send(8, file(size=13), status=409)

    def test_conflict_does_not_consume_identity(self):
        self.assign(self.plan())
        self.send(5, file())
        before = snapshot()
        self.send(6, file("duplicate"), status=409)
        self.send(6, file("i", rev=2), status=409)
        self.assertEqual(snapshot(), before)
        self.send(7, file("duplicate", rev=2))
        self.assertEqual(Packet.objects.count(), 2)

    def test_invalid_packets_do_not_reserve_slot(self):
        self.assign(self.plan())
        bad = [
            file(rev=True), file(size=0), file(size=2147483648), file(path="blank space"),
            file(name="other"), file(receipt=""), file(rev=1.0), file(size="1"),
            {**file(), "id": "alt", "what": "error", "reason": "disk"},
            {**file(), "fault": "disk"}, {**file(), "extra": None},
            {**seal(), "seal": seal()["seal"] * 2}, seal(X=1, Y=2), seal(X=False),
            {"id": "fail", "what": "bad", "reason": "disk"},
            {"receipt": "fault", "fault": "x" * 49}, {"receipt": "f", "file": []},
            {"id": "z", "what": "ok", "take": None},
        ]
        before = snapshot()
        for data in bad:
            self.send(6, data, status=400)
            self.assertEqual(snapshot(), before)
        self.assertEqual(self.send(7, file()), {"result": "new"})

    def test_fault_and_seal_are_exclusive(self):
        self.assign(self.plan())
        self.send(4, seal())
        before = snapshot()
        self.send(5, {"id": "err", "what": "error", "reason": "gpu"}, status=409)
        self.send(6, seal("retry"), status=409)
        self.assertEqual(snapshot(), before)
        self.send(7, file())
        self.assertEqual(Lease.objects.get().ended, 7)

    def test_selected_old_revision_beats_arrival_order(self):
        self.assign(self.plan())
        self.send(5, file())
        self.send(6, file("new", rev=2, path="other"))
        self.send(7, seal())
        self.assertEqual(depot.stored[("pier", "wind", 1, 0)], {"file": file()["file"]})
        before = snapshot()
        self.assertEqual(self.send(30, file()), {"result": "replay"})
        self.send(30, file("later", rev=3), status=409)
        self.assertEqual(snapshot(), before)

    def test_all_arrivals_of_three_files_and_seal(self):
        packets = [file("a", "X"), file("b", "Y", 3, 15, "s2"),
                   file("c", "Z", 8, 29, "s3"), seal(Z=8, X=1, Y=3)]
        for i, order in enumerate(permutations(packets)):
            job = self.plan(f"cut-{i}", frames=["Y", "X", "Z"])
            run = self.assign(job, at=4 + 4 * i)
            for offset, data in enumerate(order):
                self.send(run.started + offset, data, job=job.code)
                run.refresh_from_db()
                self.assertEqual(run.state, "running" if offset < 3 else "finished", order)
                self.assertEqual(run.ended, None if offset < 3 else run.started + 3)
            self.assertEqual(run.copies.get(position=3).payload,
                             {"index": [packets[i]["file"] for i in (1, 0, 2)]})

    def test_expired_rental_allows_only_known_ack(self):
        self.assign(self.plan())
        self.send(8, file())
        before = snapshot()
        self.assertEqual(self.send(14, file()), {"result": "replay"})
        self.send(14, seal(), status=409)
        self.assertEqual(snapshot(), before)

    def test_abandoned_files_do_not_cross_rentals(self):
        self.assign(self.plan(delay=1))
        self.send(5, file())
        self.send(6, {"id": "e", "what": "error", "reason": "ssd"})
        self.assertEqual(self.claim(7, boot="v2")["number"], 2)
        self.send(8, seal(), n=2, boot="v2")
        self.assertFalse(Copy.objects.exists())
        self.send(9, file(path="fresh"), n=2, boot="v2")
        self.assertEqual(Lease.objects.get(number=2).ended, 9)
        self.assertEqual(depot.stored[("pier", "wind", 2, 0)]["file"]["object"], "fresh")
        self.assertEqual(self.send(15, {"receipt": "e", "fault": "ssd"}), {"result": "replay"})

    def test_copy_storage_error_does_not_eat_final_receipt(self):
        self.assign(self.plan())
        self.send(5, file())
        before = snapshot()
        with self.assertRaises(DatabaseError), fail_insert(Copy):
            self.send(6, seal())
        self.assertEqual(snapshot(), before)
        self.assertEqual(depot.attempts, [])
        self.assertEqual(self.send(7, seal()), {"result": "new"})
        self.assertEqual(Lease.objects.get().ended, 7)


class Stage3Delivery(Station):
    def test_first_pass_only_on_outer_commit(self):
        self.assign(self.plan())
        self.send(5, file())
        with transaction.atomic():
            self.send(6, seal())
            self.assertEqual(Copy.objects.count(), 2)
            self.assertEqual(depot.attempts, [])
        self.assertEqual(depot.attempts, [("pier", "wind", 1, i) for i in (0, 1)])

    def test_rollback_never_sends_media(self):
        self.assign(self.plan())
        self.send(5, file())
        before = snapshot()
        with transaction.atomic():
            self.send(6, seal())
            transaction.set_rollback(True)
        self.assertEqual(snapshot(), before)
        self.assertEqual(depot.stored, {})
        self.assertEqual(depot.attempts, [])

    def test_partial_reel_ack_loss_and_quiet_replay(self):
        self.assign(self.plan(frames=["Y", "X"]))
        self.send(5, file())
        self.send(6, file("j", "Y", path="two"))
        keys = [("pier", "wind", 1, i) for i in range(3)]
        depot.lost_acks.add(keys[1])
        self.send(7, seal(Y=1, X=1))
        self.assertEqual(depot.attempts, keys[:2])
        self.assertEqual(depot.stored[keys[1]], {"file": file()["file"]})
        self.assertEqual(self.send(8, seal(X=1, Y=1)), {"result": "replay"})
        self.assertEqual(depot.attempts, keys[:2])
        self.assertEqual(delivery.flush(self.studio, 10, 1), 1)
        self.assertEqual(delivery.flush(self.studio, 11, 4), 1)
        self.assertEqual(depot.attempts, [keys[0], keys[1], keys[1], keys[2]])
        self.assertEqual(list(Copy.objects.order_by("position").values_list(
            "tries", "opened", "confirmed")), [(1, 7, 7), (2, 7, 10), (1, 11, 11)])

    def test_budget_skips_failed_reels_and_other_studios(self):
        a, b = ("pier", "a", 1, 0), ("pier", "b", 1, 0)
        depot.outages.update([a, b])
        self.finish("b")
        self.finish("a", 8)
        self.assertEqual(depot.attempts, [b, a])
        self.assertEqual(delivery.flush(self.other, 8, 10), 0)
        self.assertEqual(delivery.flush(self.studio, 9, 0), 0)
        self.assertEqual(delivery.flush(self.studio, 9, 1), 0)
        self.assertEqual(depot.attempts, [b, a, b])
        depot.outages.remove(b)
        self.assertEqual(delivery.flush(self.studio, 10, 8), 2)
        self.assertEqual(depot.attempts[3:], [a, b, ("pier", "b", 1, 1)])
        self.assertEqual(Copy.objects.get(run__job__code="a", position=0).tries, 2)

    def test_equal_finish_tie_and_new_head_priority(self):
        keys = [("pier", code, 1, i) for code in ("a", "z") for i in (0, 1)]
        depot.outages.update(keys[::2])
        for code in ("z", "a"):
            self.assign(self.plan(code), machine=code)
        for code in ("z", "a"):
            self.send(5, file(), job=code, machine=code)
        for code in ("z", "a"):
            self.send(6, seal(), job=code, machine=code)
        depot.outages.clear()
        self.assertEqual(delivery.flush(self.studio, 8, 3), 3)
        self.assertEqual(depot.attempts[-3:], keys[:3])

    def test_unexpected_sender_error_is_visible_and_resumable(self):
        self.assign(self.plan())
        self.send(5, file())
        with patch.object(depot, "put", side_effect=RuntimeError("worker stopped")):
            with self.assertRaises(RuntimeError):
                self.send(6, seal())
        self.assertEqual(Lease.objects.get().state, "finished")
        self.assertEqual(Copy.objects.get(position=0).opened, 6)
        self.assertEqual(delivery.flush(self.studio, 12, 2), 2)
        self.assertEqual(Copy.objects.get(position=0).tries, 2)

    def test_winter_agreement_advances_only_after_next_pass(self):
        self.finish(edition="master")
        self.assertEqual(depot.attempts, [("pier", "wind", 1, 0)])
        self.assertEqual(delivery.flush(self.studio, 7, 9), 0)
        self.vote(8, "hold")
        self.vote(9, reader="second")
        self.assertEqual(delivery.flush(self.studio, 10, 2), 0)
        self.vote(11)
        self.assertEqual(len(depot.stored), 1)
        self.assertEqual(delivery.flush(self.studio, 12, 1), 1)
        self.assertEqual(depot.attempts[-1], ("pier", "wind", 1, 1))

    def test_ballots_have_independent_replay_and_close_rules(self):
        self.assign(self.plan(edition="master"))
        self.vote(4, status=409)
        self.send(5, file())
        self.send(6, seal())
        self.vote(7, "PASS", status=400)
        self.assertEqual(self.vote(7), {"result": "new"})
        self.vote(7, "hold", status=409)
        self.assertEqual(delivery.flush(self.studio, 7, 1), 1)
        self.assertEqual(self.vote(7), {"result": "replay"})
        self.vote(8, status=409)
        self.vote(8, studio="sand", status=409)
        self.assertEqual(Review.objects.count(), 1)

    def test_child_follows_index_confirmation_not_render_or_vote(self):
        self.finish(edition="master")
        self.plan("child", parents=["wind"], priority=100)
        self.assertIsNone(self.claim(7))
        self.vote(8)
        depot.lost_acks.add(("pier", "wind", 1, 1))
        self.assertEqual(delivery.flush(self.studio, 9, 1), 0)
        self.assertIsNone(self.claim(10))
        self.assertEqual(delivery.flush(self.studio, 11, 1), 1)
        self.assertEqual(self.claim(11)["job"], "child")


class Stage4Archive(Station):
    def test_pending_preview_crosses_switch_before_index(self):
        self.switch(10)
        depot.outages.add(("pier", "wind", 1, 0))
        self.finish()
        self.vote(7)
        depot.outages.clear()
        self.assertEqual(delivery.flush(self.studio, 10, 8), 1)
        self.assertEqual(self.sheet(10), [row("wind", 1, "review", received=12, stored=12)])
        self.vote(11)
        self.assertEqual(delivery.flush(self.studio, 12, 1), 0)
        self.vote(13, reader="second")
        self.assertEqual(self.sheet(13), [row("wind", 1, "publishing", received=12, stored=12)])
        self.assertEqual(delivery.flush(self.studio, 14, 1), 1)

    def test_any_hold_wins_and_only_latest_reader_vote_counts(self):
        self.switch(0)
        self.finish(edition="master")
        self.vote(7)
        self.vote(8, reader="B")
        self.vote(9, reader="C", value="hold")
        self.assertEqual(delivery.flush(self.studio, 10, 5), 0)
        self.vote(11, reader="C")
        self.assertEqual(delivery.flush(self.studio, 12, 5), 1)
        for tick, state in [(7, "review"), (8, "publishing"), (9, "review"),
                            (11, "publishing"), (12, "public")]:
            self.assertEqual(self.sheet(tick), [row("wind", 1, state, received=12, stored=12)])

    def test_existing_authorization_survives_lost_index_ack(self):
        self.switch(8)
        depot.lost_acks.add(("pier", "wind", 1, 1))
        self.finish()
        self.vote(8, "hold", status=409)
        self.assertEqual(self.sheet(8), [row("wind", 1, "publishing", received=12, stored=12)])
        self.assertEqual(delivery.flush(self.studio, 9, 1), 1)
        index = Copy.objects.get(position=1)
        self.assertEqual((index.opened, index.tries, index.confirmed), (6, 2, 9))
        self.assertEqual(self.sheet(9)[0]["state"], "public")

    def test_winter_history_and_proxy_exemption(self):
        self.switch(10)
        self.finish(edition="master")
        self.vote(8)
        self.finish("daily", 11, submitted=9, edition="proxy")
        self.assertEqual(delivery.flush(self.studio, 12, 9), 0)
        self.assertEqual(self.sheet(8), [row("wind", 1, "publishing", received=12, stored=12)])
        self.assertEqual(self.sheet(11), [
            row("daily", 1, "public", received=12, stored=12),
            row("wind", 1, "review", received=12, stored=12),
        ])

    def test_expiry_without_sweep_and_pulse_time_travel(self):
        self.assign(self.plan(delay=4))
        self.pulse(10)
        self.pulse(16)
        before = snapshot()
        for tick, expected in [(1, row("wind")), (9, row("wind", 1, "running", 14)),
                               (10, row("wind", 1, "running", 20)),
                               (19, row("wind", 1, "running", 26)),
                               (26, row("wind", 1, "retry", 30)),
                               (30, row("wind", 1))]:
            self.assertEqual(self.sheet(tick), [expected])
        self.assertEqual(snapshot(), before)
        self.assertEqual(self.sheet(0), [])

    def test_failed_and_recovered_runs_storage_and_history(self):
        self.assign(self.plan(delay=2))
        self.send(5, file(size=7))
        self.send(6, {"receipt": "lost", "fault": "render"})
        self.assign(Job.objects.get(), at=8, number=2, boot="back")
        self.send(9, file("b", rev=4, size=40), n=2, boot="back")
        self.send(10, file(), n=2, boot="back")
        self.send(11, seal(), n=2, boot="back")
        before, external = snapshot(), depot.attempts[:]
        self.assertEqual(self.sheet(11), [row("wind", 2, "public", received=59, stored=12)])
        self.assertEqual(self.sheet(9), [row("wind", 2, "running", 18, received=47)])
        self.assertEqual(self.sheet(7), [row("wind", 1, "retry", 8, received=7)])
        self.assertEqual(self.sheet(5), [row("wind", 1, "running", 14, received=7)])
        self.assertEqual((snapshot(), depot.attempts), (before, external))

    def test_solstice_editorial_replay(self):
        self.studio.slug = "quay"
        self.studio.save()
        catalog.import_plan(self.studio, "solstice.jsonl")
        a = dict(studio="quay", machine="R3", boot="north")
        b = dict(studio="quay", machine="R9", boot="dawn")
        self.assertEqual(self.claim(4, **a)["job"], "swell")
        self.assertEqual(self.claim(5, ["cpu"], **b)["job"], "titles")
        self.send(6, dict(id="1", what="file", frame="F8", version=3, path="x3", size=120),
                  job="swell", **a)
        self.send(8, seal("2", F7=2, F8=3), job="swell", **a)
        self.send(9, file("3", "F8", 4, 34, "x4"), job="swell", **a)
        self.send(11, dict(id="4", what="file", frame="F7", version=2, path="y2", size=86),
                  job="swell", **a)
        self.send(12, file("1", "F8", 3, 120, "x3"), job="swell", **a)
        self.assertEqual(self.claim(19, ["cpu"], studio="quay", machine="R9", boot="noon")["job"],
                         "matte")
        self.assertEqual(self.sheet(20, "quay"), [
            row("matte", 1, "running", 49),
            row("mix", state="blocked", waiting=["swell", "titles"]),
            row("swell", 1, "review", received=240, stored=206),
            row("titles", 1, "retry", 22),
        ])
        self.assertEqual(self.sheet(5, "quay"), [
            row("swell", 1, "running", 22), row("titles", 1, "running", 17),
        ])
        self.assertEqual(self.sheet(49, "quay")[0], row("matte", 1, "exhausted"))

    def test_partial_confirmation_and_pending_dependency_across_studios(self):
        self.plan("child", parents=["wind", "missing", "ghost"])
        self.plan("wind", studio=self.other)
        self.assign(self.plan(frames=["X", "Y"]))
        self.send(5, file())
        self.send(6, file("y", "Y", size=18))
        depot.lost_acks.add(("pier", "wind", 1, 1))
        self.send(7, seal(X=1, Y=1))
        delivery.flush(self.studio, 8, 1)
        delivery.flush(self.studio, 9, 1)
        self.assertEqual(self.sheet(7), [
            row("child", state="blocked", waiting=["ghost", "missing", "wind"]),
            row("wind", 1, "copying", received=30, stored=12),
        ])
        self.assertEqual(self.sheet(8)[1], row("wind", 1, "publishing", received=30, stored=30))
        self.assertEqual(self.sheet(9)[0]["waiting"], ["ghost", "missing"])
        self.assertEqual(self.sheet(10, "sand"), [row("wind")])

    def test_full_shift_select_budget(self):
        self.switch(40)
        jobs = Job.objects.bulk_create([
            Job(studio=self.studio, code=f"shot-{n:03d}", submitted=1, frames=["X"], edition="master")
            for n in range(120)
        ])
        runs = Lease.objects.bulk_create([
            Lease(job=j, number=1, machine=j.code, boot="A", started=3, expires=33,
                  state="finished", ended=9) for j in jobs
        ])
        Packet.objects.bulk_create([
            Packet(run=r, receipt="i", at=7, slot="file/X/1", body={"file": file()["file"]})
            for r in runs
        ] + [
            Packet(run=r, receipt="s", at=9, slot="end", body={"seal": {"X": 1}}) for r in runs
        ])
        copies, votes, expected = [], [], []
        for i, run in enumerate(runs):
            group = i % 4
            state = ("public", "review", "publishing", "copying")[group]
            media = 9 if group != 3 else None
            launch = 9 if group == 0 else None
            copies.append(Copy(run=run, position=0, payload={"file": file()["file"]},
                               tries=1, opened=9, confirmed=media))
            copies.append(Copy(run=run, position=1, payload={"index": [file()["file"]]},
                               tries=int(group == 0), opened=launch, confirmed=launch))
            votes.append(Review(run=run, reader="a", at=9 if group == 0 else 42, vote="pass"))
            if group == 2:
                votes.append(Review(run=run, reader="b", at=43, vote="pass"))
            expected.append(row(run.job.code, 1, state, received=12, stored=12 if media else 0))
        Copy.objects.bulk_create(copies)
        Review.objects.bulk_create(votes)
        with CaptureQueriesContext(connection) as queries:
            rows = self.sheet(50)
        self.assertEqual(rows, expected)
        selects = sum(q["sql"].lstrip().upper().startswith("SELECT") for q in queries)
        self.assertLessEqual(selects, 10)
