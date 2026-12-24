"""Synthetic archive fixtures only. No grading or model access."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import report
else:
    import report


def dump(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def create(base, assignment, status="verified"):
    slot = assignment["slot_id"]
    path = base / slot
    path.mkdir()
    run = "synthetic-" + slot
    row = dict(assignment, method=assignment["method"].lower())
    dump(path / "manifest.json", dict(runId=run, row=row, model="offline", block_id="synthetic",
                                      started="2026-01-01T10:00:00Z", cli="test", effort="medium"))
    result = dict(run_id=run, status=status, requests_seen=4, wall_ms=12500, main_compactions=1,
                  team_compactions=2, main_input_tokens=300, helper_input_tokens=100,
                  team_input_tokens=400, main_output_tokens=120, helper_output_tokens=50,
                  team_output_tokens=170, cached_input_tokens=240, main_peak_input_tokens=165,
                  main_window_tokens=330, helper_peak_input_tokens=90, helpers_launched=1,
                  max_parallel_helpers=1, source_calls=1)
    dump(path / "result.json", result)
    (path / "raw_results.csv").write_text(f"run_id,status\n{run},{status}\n", encoding="utf-8")
    events = [dict(type="run_start"), dict(type="usage"), dict(type="check_end"),
              dict(type="milestone", ordinal=1, revision="initial", changed=True, checked=False),
              dict(type="submission", ordinal=4, revision="last", changed=True, checked=True),
              dict(type="run_end", status=status)]
    (path / "events.jsonl").write_text("".join(json.dumps(dict(run_id=run, **e)) + "\n" for e in events),
                                       encoding="utf-8")
    (path / "workers.csv").write_text(f"run_id,role,worker_id\n{run},lead,L\n{run},builder,B\n")
    (path / "usage_events.csv").write_text(f"run_id,event_type\n{run},usage\n")
    (path / "source_calls.csv").write_text(f'run_id,path\n{run},"a,b"\n')
    good = dict(passed=True, checks=[dict(id="suite.Test.test_it", status="pass")])
    defective = dict(passed=False, checks=[dict(id="suite.Test.test_it", status="fail")])
    dump(path / "evaluation.json", dict(public=good, private=good, history=[good]*3, regressions=defective))
    return path


class ArchiveReport(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name) / "inputs"
        self.base.mkdir()
        self.out = self.base.parent / "report"
        self.plan = report.decisions.schedule()

    def test_automated_results_and_separate_starter_control(self):
        folder = create(self.base, self.plan[0])
        original = (folder / "result.json").read_bytes()
        result = report.export(self.base, self.out)
        self.assertEqual(result["stage"], "pilot")
        self.assertEqual(result["pilot"]["passes"], 1)
        row, = table(self.out / "raw_results.csv")
        self.assertEqual((row["status"], row["method"], row["elapsed_s"]), ("pass","Codex","12.5"))
        self.assertEqual((row["lead_fraction"], row["team_input"], row["team_tokens"]), ("0.5","400","570"))
        self.assertEqual((row["peak_workers"], row["invocations"], row["auto_compactions"]), ("2","2","2"))
        self.assertEqual((row["requests_seen"], row["model_requests"], row["visible_checks"]), ("4","1","1"))
        self.assertEqual(row["starter_assertions"], "1")
        self.assertEqual(table(self.out / "source_calls.csv")[0]["path"], "a,b")
        self.assertEqual(len(table(self.out / "checks.csv")), 6)
        stages = table(self.out / "check_counts.csv")
        self.assertEqual([r["revision"] for r in stages], ["initial","","","last","last",""])
        self.assertEqual([r["pass"] for r in stages], ["1","1","1","1","1","0"])
        self.assertEqual(stages[-1]["target"], "starter")
        self.assertIn("Manual evidence", (self.out / "report.md").read_text(encoding="utf-8"))
        self.assertEqual((folder / "result.json").read_bytes(), original)
        with self.assertRaises(FileExistsError):
            report.export(self.base, self.out)

    def test_all_statuses_and_partial_telemetry(self):
        for status, expected in report.STATUS.items():
            with self.subTest(status=status):
                base = self.base / status
                base.mkdir()
                folder = create(base, self.plan[0], status)
                if status != "verified":
                    (folder / "evaluation.json").unlink()
                dump(folder / "result.json", dict(status=status, main_input_tokens="60", helper_input_tokens=""))
                row, = report.collect(base)
                self.assertEqual(row["status"], expected)
                self.assertEqual(row["lead_input"], 60)
                self.assertIsNone(row["helper_input"])
                self.assertIsNone(report.decisions.analyze([row])["pilot"]["team_tokens"])

    def test_milestone_counts_are_separate_from_delivery(self):
        folder = create(self.base, self.plan[0])
        good = dict(passed=True, checks=[dict(id="x", status="pass")])
        broken = dict(passed=False, checks=[dict(id="x", status="error")])
        dump(folder / "evaluation.json", dict(public=good, private=good, history=[good,broken,good]))
        row, = report.collect(self.base)
        self.assertEqual((row["status"], row["check_counts"][1]["error"]), ("pass", 1))
        dump(folder / "evaluation.json", dict(public=good, private=broken))
        row, = report.collect(self.base)
        self.assertEqual((row["status"], row["checks_failed"]), ("pending", 1))
        dump(folder / "evaluation.json", dict(public=good, private=good, detects=False))
        row, = report.collect(self.base)
        self.assertEqual(row["status"], "pending")
        dump(folder / "evaluation.json", dict(public=good, private=good))
        row, = report.collect(self.base)
        self.assertEqual((row["status"], row["starter_assertions"]), ("pass", None))
        (folder / "evaluation.json").unlink()
        row, = report.collect(self.base)
        self.assertEqual((row["status"], row["public_count"]), ("pending", None))

    def test_interrupted_archive_does_not_count_as_a_valid_pass(self):
        folder = create(self.base, self.plan[0])
        (folder / "result.json").write_text('{"status":')
        (folder / "events.jsonl").write_text('{"type":"usage"}\n{')
        (folder / "workers.csv").unlink()
        (self.base / self.plan[1]["slot_id"]).mkdir()
        result = report.export(self.base, self.out)
        self.assertEqual(result["stage"], "review")
        self.assertEqual((result["pilot"]["first_launches"], result["pilot"]["valid"]), (1,0))
        row, = table(self.out / "raw_results.csv")
        self.assertEqual((row["invocations"], row["elapsed_s"], row["status"]), ("","","pending"))
        self.assertIn("Missing or incomplete events.jsonl", row["warnings"])

    def test_mixed_runs_are_rejected(self):
        folder = create(self.base, self.plan[0])
        (folder / "workers.csv").write_text("run_id,role\nstray,lead\n")
        with self.assertRaisesRegex(ValueError, "Mixed runs"):
            report.collect(self.base)

    def test_full_schedule_and_no_automatic_adoption(self):
        for i, plan in enumerate(self.plan):
            passed = i == 0 if i < 3 else plan["arm"] != "A"
            create(self.base, plan, "verified" if passed else "did_not_pass")
        result = report.export(self.base, self.out)
        self.assertEqual(result["stage"], "complete")
        self.assertTrue(result["exploratory"])
        self.assertEqual(result["comparisons"]["C"]["wins"], 6)
        self.assertEqual(len(table(self.out / "check_counts.csv")), 6*39)


if __name__ == "__main__":
    unittest.main()
