"""Offline comparison checks. All generated inputs and reports stay in temporary folders."""
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare


def read_csv(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "out"
        self.old, self.new = self.block(1)

    def block(self, start):
        files = []
        for fresh in (False, True):
            block = f"block-{start}-{fresh}"
            path = self.root / (block + ".csv")
            rows = []
            for n in range(start, start+3):
                for arm in "ABCDRPX":
                    mission = f"F{n:02}"
                    sid = f"{mission}-1-{arm}"
                    guided = fresh and arm != "A"
                    fail = arm == "C" and n in ((2, 3) if fresh else (1, 3))
                    extra = 0 if not fresh else (10 if arm == "A" else 20)
                    team = 100*n + extra
                    rows.append(dict(slot_id=sid, arm=arm, mission=mission, block_id=block,
                        run_id=f"{block}-{sid}", method=compare.METHOD[arm], phase="scored",
                        repeat=1, effort="medium", messages=4, compaction="default", retry_of="",
                        model="model", cli="cli", protocol_deviation="", status="fail" if fail else "pass",
                        optional_guides="directory_maps" if guided else "none",
                        added_navigation="progressive_root" if guided else ("app_map_only" if arm=="B" else "none"),
                        lead_input=team-10, helper_input=10, team_input=team,
                        cached_input=40, uncached_input=team-40, team_output=10,
                        lead_output=8, helper_output=2, team_tokens=team+10,
                        lead_peak=10+n+(1 if fresh else 0), lead_capacity=100, auto_compactions=0,
                        faults_detected=n if fresh else 1, faults_total=2*n, elapsed_s=n+0.5))
            write_csv(path, rows[::-1] if fresh else rows)
            files.append(path)
        return files

    def test_matched_changes_include_failures_and_pooled_coverage(self):
        rows = {r["arm"]: r for r in compare.compare(self.old, self.new, self.out)}
        self.assertEqual(len(read_csv(self.out / "pairs.csv")), 21)
        c = rows["C"]
        self.assertEqual([c[k] for k in ("retained", "gained", "lost", "failed_both")], [0, 1, 1, 1])
        self.assertEqual(c["fresh_team_input"], 660)
        self.assertEqual(c["delta_team_input"], 60)
        self.assertEqual(c["team_input_change_pct"], 10)
        self.assertEqual(c["delta_less_plain_team_input"], 30)
        self.assertEqual(c["fresh_vs_guided_codex_team_input"], 0)
        self.assertAlmostEqual(c["delta_peak_pct"], 1)
        self.assertAlmostEqual(c["delta_less_plain_peak_pct"], 0)
        self.assertEqual(c["delta_coverage_pct"], 25)
        self.assertEqual(c["fresh_elapsed_s"], 7.5)
        self.assertEqual(c["fresh_mean_verified_s"], 1.5)
        self.assertIsNone(c["fresh_score"])
        self.assertEqual(rows["A"]["fresh_score"], 100)
        self.assertAlmostEqual(rows["B"]["fresh_score"], 100 * (4 + 3 * 630/660)/7)
        self.assertIn("root map only", (self.out / "comparison.md").read_text(encoding="utf8"))
        with self.assertRaises(FileExistsError):
            compare.compare(self.old, self.new, self.out)

    def test_two_pairs_cli_rescores_all_six_together(self):
        old2, new2 = self.block(4)
        subprocess.run([sys.executable, "-B", str(HERE/"compare.py"), "--pair", self.old, self.new,
                        "--pair", old2, new2, "--output", self.out], check=True, capture_output=True)
        rows = {r["arm"]: r for r in read_csv(self.out / "comparison.csv")}
        self.assertEqual(len(read_csv(self.out / "pairs.csv")), 42)
        self.assertEqual(rows["A"]["retained"], "6")
        self.assertEqual(rows["C"]["retained"], "3")
        self.assertAlmostEqual(float(rows["B"]["fresh_score"]), 100 * (4 + 3 * 2160/2220)/7)

    def test_missing_values_do_not_become_zero(self):
        rows = read_csv(self.new)
        rows[0].update(lead_peak="", faults_detected="", faults_total="", elapsed_s="")
        write_csv(self.new, rows)
        scores = compare.compare(self.old, self.new, self.out)
        self.assertTrue(all(r["fresh_score"] is None for r in scores))
        x = next(r for r in scores if r["arm"] == "X")
        for key in ("fresh_peak_pct", "delta_coverage_pct", "delta_elapsed_s"):
            self.assertIsNone(x[key])

    def test_reject_unmatched_slots_and_wrong_treatments_before_writing(self):
        original = read_csv(self.new)
        for change in (dict(status="infra"), dict(retry_of="other"), dict(added_navigation="none"),
                       dict(optional_guides="none"), dict(protocol_deviation="missing_usage"),
                       dict(slot_id=original[1]["slot_id"]), dict(run_id=original[1]["run_id"]),
                       dict(faults_total="999"), dict(team_input="10"), dict(model="changed")):
            with self.subTest(change=change):
                write_csv(self.new, [original[0] | change, *original[1:]])
                with self.assertRaises(ValueError):
                    compare.compare(self.old, self.new, self.out)
                self.assertFalse(self.out.exists())
        write_csv(self.new, original)
        with self.assertRaises(ValueError):
            compare.compare([self.old, self.old], [self.new, self.new], self.out)

    def test_archived_v4_scores(self):
        root = HERE.parent/"workflow_v4"
        scores = compare.score(compare.read(root/"results"/"raw_results.csv", False))
        published = [r for r in read_csv(root/"efficiency.csv") if r["scope"] == "all"]
        self.assertEqual(len(published), 7)
        for row in published:
            arm = "B" if row["workflow"] == "Codex + map" else next(
                a for a, label in compare.ARMS.items() if label == row["workflow"])
            item = scores[arm]
            self.assertEqual(item["rank"], int(row["rank"]))
            if row["score"]:
                self.assertAlmostEqual(item["score"], float(row["score"]))
            else:
                self.assertIsNone(item["score"])


if __name__ == "__main__":
    unittest.main()
