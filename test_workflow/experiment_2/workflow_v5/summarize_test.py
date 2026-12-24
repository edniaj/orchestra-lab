"""Offline tests. Run py -3.12 -B -m unittest -v summarize_test in this directory."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import summarize
else:
    import summarize


def row(arm, mission="F04", status="pass", **changes):
    record = dict(slot_id=f"{mission}-1-{arm}", mission=mission, arm=arm, status=status,
                  lead_peak=200, lead_capacity=1000, lead_fraction=.2,
                  lead_input=500, helper_input=300, team_input=800, cached_input=700,
                  team_output=40, team_tokens=840, elapsed_s=60,
                  faults_detected=3, faults_total=4, private_passes=10, private_count=10)
    return record | changes


class TestReport(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parents[3] / ".benchmarks"
        scratch.mkdir(exist_ok=True)
        folder = TemporaryDirectory(dir=scratch)
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def load(self, rows):
        summarize.build(self.out, rows)
        html = (self.out / "index.html").read_text(encoding="utf8")
        self.assertEqual(html.count("</script>"), 2)
        return json.loads(html.split('type="application/json">')[1].split("</script>")[0])

    def csv(self, name):
        with (self.out / name).open(encoding="utf8", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_complete_and_both_references(self):
        rows = [row(a, m) for a in "ABCDRPX" for m in ("F04", "F05", "F06")]
        rows[3].update(status="fail", elapsed_s=50)
        data = self.load(rows)
        self.assertEqual(len(data["slots"]), 21)
        stats = self.csv("arm_summary.csv")
        self.assertEqual(len(stats), 7)
        b = next(s for s in stats if s["arm"] == "B")
        self.assertEqual([b[k] for k in ("passes", "valid", "tokens_per_pass", "uncached_input",
                                        "verified_seconds_mean", "termination_seconds_mean")],
                         ["2", "3", "1260.0", "300", "60", "50"])
        pairs = self.csv("paired.csv")
        self.assertEqual(len(pairs), 33)
        self.assertEqual({(p["baseline"], p["pass_delta"]) for p in pairs if p["slot_id"] == "F04-1-B"},
                         {("A", "-1"), ("C", "-1")})
        self.assertIn("2/3", (self.out / "report.md").read_text(encoding="utf8"))
        with self.assertRaises(FileExistsError):
            summarize.build(self.out, rows)

    def test_missingness_and_bounds(self):
        data = self.load([row("A"), row("A", "F05", "fail", cached_input=None),
                          row("X", status="infra", workers=None, usage_events=None),
                          row("X", "F05", "pending"), row("X", "F06")])
        stats = {s["arm"]: s for s in data["stats"]}
        self.assertIsNone(stats["A"]["uncached_input"])
        self.assertEqual(stats["A"]["uncached_input_n"], 1)
        self.assertEqual(stats["X"]["started"], 3)
        self.assertEqual(stats["X"]["valid"], 1)
        self.assertEqual(stats["C"]["unstarted"], 3)
        self.assertIsNone(stats["C"]["team_input"])
        x = next(c for c in data["contrasts"] if c["baseline"] == "A" and c["arm"] == "X")
        self.assertEqual((x["valid"], x["pass_delta"], x["worst"], x["best"]), (0, None, -1, 2))
        self.assertFalse(any(p["pass_delta"] for p in self.csv("paired.csv")))

    def test_separate_lead_sessions_and_safe_embedding(self):
        workers = [dict(worker_id=id_, role=role) for id_, role in
                   [("lead-research", "lead"), ("lead", "lead"), ("other", "researcher")]]
        usage = [dict(worker_id=id_, stage="request-1", event_type=kind,
                      event_no=str(n), input_tokens="200", window_tokens="1000")
                 for id_, kind, n in [("lead", "usage", 10), ("other", "usage", 7),
                                      ("lead-research", "usage", 4), ("lead", "compaction", 5)]]
        data = self.load([row("X", workers=workers, usage_events=usage, assessment="</script><script>")])
        calls = next(r for r in data["slots"] if r["slot_id"] == "F04-1-X")["calls"]
        self.assertEqual([c["worker"] for c in calls], ["lead-research", "lead"])
        self.assertEqual(calls[0]["window_tokens"], 1000)

    def test_reject_mixed_or_unplanned_data(self):
        for rows in ([row("A"), row("A")], [row("A", block_id="one"), row("X", block_id="two")],
                     [row("A", compaction="early")], [row("A", "P01")]):
            with self.assertRaises(ValueError):
                summarize.build(self.out, rows)
        self.assertFalse(list(self.out.iterdir()))


if __name__ == "__main__":
    unittest.main()
