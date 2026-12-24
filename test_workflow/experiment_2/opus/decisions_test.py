"""Offline synthetic exercises of the Study 1 protocol. No model or grader calls."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if __package__:
    from . import decisions as d
else:
    import decisions as d


SCORED = ('M01', 'M02', 'M05', 'M06', 'M09', 'M10')


def synthetic(wins=3, losses=0):
    """Each plain mission passes once. Both alternatives win or lose by one pass."""
    records = []
    for s in d.schedule():
        arm = s["arm"]
        number = 0 if s["phase"] == "pilot" else SCORED.index(s["mission"]) + 1
        if s["phase"] == "pilot":
            passed = s["mission"] == "P01"
        elif arm != "A" and number <= wins:
            passed = True
        elif arm != "A" and number > 6 - losses:
            passed = False
        else:
            passed = int(s["repeat"]) == (1 if number <= 3 else 2)
        records.append(dict(slot_id=s["slot_id"], run_id="run-" + s["slot_id"], block_id="synthetic",
                            status="pass" if passed else "fail", reason=None if passed else "timeout",
                            lead_peak=90 if arm == "C" and number <= 5 else 100,
                            lead_capacity=1000, helper_peak=15, lead_input=150, helper_input=20,
                            cached_input=60, team_output=30, auto_compactions=0, elapsed_s=2 if passed else 9))
    return records


def find(records, slot):
    return next(r for r in records if r["slot_id"] == slot)


def read_csv(folder, name):
    with (folder / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class AllocationTests(unittest.TestCase):
    def test_selected_slots(self):
        slots = d.schedule()
        self.assertEqual({s['mission'] for s in slots if s['phase'] == 'pilot'}, {'P01', 'P03', 'P05'})
        self.assertEqual({s['slot_id'] for s in slots if s['phase'] == 'scored'},
                         {f'{m}-{r}-{a}' for m in SCORED for r in (1, 2) for a in 'ABC'})
        self.assertEqual(len(slots), 39)

    def test_order_and_stages(self):
        rows = synthetic()
        for count, name, end in ((0, "pilot", 3), (2, "pilot", 3), (3, "round1", 21),
                                 (20, "round1", 21), (21, "round2", 39), (38, "round2", 39),
                                 (39, "complete", 39)):
            with self.subTest(count=count):
                report = d.analyze(rows[:count])
                self.assertEqual(report["stage"], name)
                self.assertEqual(report["remaining"], [r["slot_id"] for r in rows[count:end]])
        # Parallel completion order within the same round is immaterial.
        self.assertEqual(d.analyze(rows), d.analyze(rows[:3] + rows[3:21][::-1] + rows[21:]))

    def test_pilot_excludes_historical_and_stops_outside_middle(self):
        rows = synthetic()[:3]
        for count in range(4):
            with self.subTest(count=count):
                for i, row in enumerate(rows):
                    row["status"] = "pass" if i < count else "fail"
                report = d.analyze(rows)
                self.assertEqual(report["stage"], "round1" if count in (1, 2) else "pilot_stop")
                self.assertEqual(report["arms"]["A"]["valid"], 0)
        with self.assertRaises(ValueError):
            d.analyze([dict(rows[0], slot_id="C1")])

    def test_round_one_stop_boundaries_require_every_slot(self):
        rows = synthetic()[:21]
        plain = [r for r in rows[3:] if r["slot_id"].endswith("A")]
        others = [r for r in rows[3:] if r not in plain]
        for a, extra, stop in ((6, 0, True), (5, 0, False), (0, 1, True), (1, 1, False),
                               (0, 0, True), (1, 0, True), (0, 2, False)):
            with self.subTest(plain=a, others=extra):
                for row in rows[3:]:
                    row["status"] = "pass" if row in plain[:a] + others[:extra] else "fail"
                self.assertEqual(d.analyze(rows[:-1])["stage"], "round1")
                report = d.analyze(rows)
                self.assertEqual(report["stage"], "round1_stop" if stop else "round2")
                self.assertTrue(report["exploratory"])
                self.assertEqual(len(report["remaining"]), 0 if stop else 18)

    def test_crossing_stage_gates_triggers_review(self):
        rows = synthetic()
        for records in (rows[3:], rows[:3] + rows[21:], rows[::-1],
                        [dict(r, status="pass") for r in rows],
                        rows[:3] + [dict(r, status="fail") for r in rows[3:]]):
            result = d.analyze(records)
            self.assertEqual(result["stage"], "review")
            self.assertTrue(result["issues"])
            self.assertEqual(result["remaining"], [])
            self.assertTrue(result["exploratory"])

    def test_unresolved_incident_then_explicit_replacement(self):
        rows = synthetic()
        broken = find(rows, "M01-1-A")
        broken.update(status="pending")
        self.assertEqual(d.analyze(rows[:21])["stage"], "review")
        broken.update(status="infra", blind_review=True, lead_input=99999)
        self.assertEqual(d.analyze(rows[:21])["remaining"], [])
        replacement = dict(broken, status="pass", run_id="new-id", retry_of=broken["run_id"],
                           authorized=True, lead_input=150)
        report = d.analyze(rows[:21] + [replacement] + rows[21:])
        self.assertEqual(report["stage"], "complete")
        a = report["arms"]["A"]
        self.assertEqual((a["first_passes"], a["first_launches"], a["infra"]), (5, 12, 1))
        self.assertEqual((a["passes"], a["valid"], a["lead_input"]), (6, 12, 1800))

    def test_no_implicit_reruns(self):
        first = dict(synthetic()[0], status="infra", blind_review=True)
        retry = dict(first, status="pass", retry_of=first["run_id"], authorized=True, run_id="new")
        for rows in ([first, first], [retry], [dict(first, blind_review=False), retry],
                     [first, dict(retry, authorized=1)], [first, dict(retry, retry_of="stale")],
                     [dict(first, status="fail"), retry], [dict(first, status="pass"), retry],
                     [dict(first, status="pending"), retry]):
            with self.assertRaises(ValueError):
                d.analyze(rows)

    def test_reject_mixed_blocks_conditions_and_invalid_measurements(self):
        row1, row2 = synthetic()[:2]
        for key, value in (("block_id", "other"), ("status", "success"), ("run_id", row1["run_id"]),
                           ("compaction", "early"), ("arm", "B"), ("effort", "high"), ("method", "Ryan"),
                           ("lead_peak", -1), ("lead_capacity", 0), ("helper_input", False),
                           ("cached_input", 300), ("team_input", 100), ("team_tokens", 201),
                           ("elapsed_s", float("nan")), ("facts", {"support": True})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                d.analyze([row1, dict(row2, **{key: value})])

    def test_schedule_pins(self):
        with patch.dict(d.SCHEDULE, {"pilots.csv": "changed"}):
            with self.assertRaisesRegex(ValueError, "Changed schedule"):
                d.analyze([])


class ComparisonTests(unittest.TestCase):
    def test_all_mission_counts_are_descriptive(self):
        for wins, losses in ((6, 0), (5, 1), (2, 2), (0, 6), (0, 0)):
            with self.subTest(wins=wins, losses=losses):
                report = d.analyze(synthetic(wins, losses))
                self.assertEqual(report["stage"], "complete")
                self.assertTrue(report["exploratory"])
                for arm, c in report["comparisons"].items():
                    self.assertEqual(c["baseline"], "A")
                    self.assertEqual((c["wins"], c["losses"], c["ties"]), (wins, losses, 6 - wins - losses))
                    self.assertEqual(c["valid_pairs"], 12)
                    self.assertFalse(set(c).intersection({"delivery_ok", "qualifies", "sensitive",
                                                          "context_ok", "cost_ok", "efficiency_ok"}))
                    self.assertFalse(any(k.endswith("meets_rule") for k in c))

    def test_context_uses_each_attempt_and_strict_mission_means(self):
        rows = synthetic()
        find(rows, "M01-1-C")["lead_peak"] = 109
        self.assertEqual(d.analyze(rows)["comparisons"]["C"]["lower_peaks"], 5)
        find(rows, "M01-2-C")["lead_peak"] = 91
        results = d.analyze(rows)["comparisons"]
        self.assertEqual(results["C"]["lower_peaks"], 4)
        self.assertEqual(results["B"]["lower_peaks"], 0)

    def test_input_plus_output_includes_failures_and_excludes_double_cached(self):
        rows = synthetic()
        for row in rows:
            if row["slot_id"].endswith("C"):
                row.update(helper_input=120, elapsed_s=10**7)
        report = d.analyze(rows)
        c = report["arms"]["C"]
        self.assertEqual((c["team_input"], c["team_output"], c["team_tokens_per_pass"]), (3240, 360, 400))
        self.assertEqual(report["comparisons"]["C"]["joint_passes"], 6)
        failed = find(rows, "M06-1-C")
        self.assertEqual(failed["status"], "fail")
        failed["team_output"] += 1
        revised = d.analyze(rows)
        contrast = revised["comparisons"]["C"]
        self.assertEqual(revised["arms"]["C"]["team_tokens_per_pass"], 3601 / 9)
        self.assertEqual(contrast["joint_team_tokens_delta_mean"], 100)

    def test_missing_critical_work_or_zero_deliveries(self):
        for field in ("lead_peak", "helper_input", "team_output", "lead_input"):
            rows = synthetic()
            find(rows, "M06-1-A")[field] = None
            result = d.analyze(rows)
            if field == "lead_peak":
                self.assertIsNone(result["arms"]["A"]["lead_peak_mean"])
                self.assertEqual(result["comparisons"]["C"]["peak_pairs"], 5)
            else:
                self.assertIsNone(result["arms"]["A"]["team_tokens_per_pass"])
        rows = synthetic()
        for row in rows[3:]:
            if row["slot_id"].endswith("A"):
                row["status"] = "fail"
        result = d.analyze(rows)
        self.assertIsNone(result["arms"]["A"]["team_tokens_per_pass"])

    def test_one_missing_result_changes_the_win_bounds(self):
        report = d.analyze(r for r in synthetic() if r["slot_id"] != "M01-2-C")
        c = report["comparisons"]["C"]
        self.assertEqual((c["wins"], c["ties"], c["valid_pairs"]), (2, 3, 11))
        self.assertEqual((c["worst_wins"], c["best_wins"]), (2, 3))
        self.assertEqual((c["all_fail_wins"], c["all_pass_wins"]), (2, 3))
        self.assertEqual(report["arms"]["C"]["failures"], 3)
        self.assertEqual(report["arms"]["C"]["not_started"], 1)

    def test_compaction_counts_are_descriptive_only(self):
        rows = synthetic()
        for row in rows:
            row["restarts"] = 2
            row["auto_compactions"] = 0 if row["slot_id"].endswith("A") and row in rows[3:] else 3
        plain = [r for r in rows[3:] if r["slot_id"].endswith("A")]
        for i in range(12):
            plain[i]["auto_compactions"] = 20
            report = d.analyze(rows)
            self.assertNotIn("stress", report)
            self.assertEqual(report["compaction"], dict(observed=12, automatic_attempts=i + 1))
        del plain[-1]["auto_compactions"]
        self.assertEqual(d.analyze(rows)["compaction"], dict(observed=11, automatic_attempts=11))


class ReportingTests(unittest.TestCase):
    def test_empty_and_non_overwriting(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "report"
            report = d.export([], out)
            self.assertEqual(report, d.analyze([]))
            ledger = read_csv(out, "allocation.csv")
            self.assertEqual(len(ledger), 39)
            self.assertTrue(all(r["status"] == "not_started" for r in ledger))
            self.assertEqual(read_csv(out, "raw_results.csv"), [])
            self.assertEqual(len(read_csv(out, "pairs.csv")), 24)
            self.assertEqual(len(read_csv(out, "missions.csv")), 12)
            self.assertIn("No launch is authorized", (out / "report.md").read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                d.export(synthetic(), out)

    def test_per_launch_export_preserves_unknowns_facts_and_original_records(self):
        rows = synthetic()
        row = find(rows, "M01-1-C")
        row["facts"] = [dict(applied=True, supported=None, reviewers_agree=False),
                        dict(applied=False, supported="inapplicable", reviewers_agree=True)]
        row["source_calls"] = [dict(path="release,2", excerpt="old\nnew")]
        row["cached_input"] = None
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "report"
            result = d.export(iter(rows), out)
            self.assertEqual(result, json.loads((out / "decision.json").read_text(encoding="utf-8")))
            self.assertEqual(rows, [json.loads(line) for line in (out / "records.jsonl").read_bytes().splitlines()])
            self.assertEqual(read_csv(out, "source_calls.csv")[0]["excerpt"], "old\nnew")
            self.assertEqual(read_csv(out, "facts.csv")[1]["supported"], "inapplicable")
            raw = find(read_csv(out, "raw_results.csv"), row["slot_id"])
            self.assertEqual((raw["cached_input"], raw["lead_fraction"], raw["team_tokens"]), ("", "0.09", "200"))
            a = result["arms"]["C"]
            self.assertEqual((a["supported"], a["applied"], a["reviewers_agree"]), (None, 1, 1))
            self.assertEqual((a["cached_input"], a["cached_input_n"]), (None, 11))
            report = (out / "report.md").read_text(encoding="utf-8")
            self.assertIn("descriptive only", report)
            self.assertIn("six paired missions", report)
            self.assertNotIn("Qualifies", report)


if __name__ == "__main__":
    unittest.main()
