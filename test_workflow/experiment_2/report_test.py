"""Offline report regression tests. Only the assignment tables are read from the repo."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import report
else:
    import report


PLAIN = "R1-medium-original-default-codex"
GUIDED = "R1-medium-guided-default-codex"
METHOD = "R1-medium-guided-default-v1"


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.out = self.base / "report"
        self.plan = {p["attempt_id"]: p for name in ("held_out.csv", "calibration.csv")
                     for p in report.table(report.ROOT / name)}

    def attempt(self, key, tokens, status="verified", image="image", **fields):
        p = self.plan[key]
        d = self.base / key
        d.mkdir()
        hashes = dict.fromkeys(("fixture", "briefs", "delivery", "runner", "pin", "hidden", "reference"), "x")
        hashes.update(map=p["repo_setup"], research=p["method"])
        manifest = dict(row=p, runId=key, model="fixture", effort=p["effort"], hashes=hashes,
                        trigger=18500 if p["compaction"] == "early_compaction" else None,
                        limits={}, cli="cli", host="host", image=image)
        (d / "manifest.json").write_text(json.dumps(manifest))
        if status is None:
            return
        result = dict(run_id=key, status=status, one_shot_pass=status == "verified",
                      root_map_loaded=p["repo_setup"] == "guided", team_input_tokens=tokens,
                      team_output_tokens=10, pressure=dict(peak=.4, sustained=5, distinct=True, meets=True),
                      requests_seen=4, **fields)
        (d / "result.json").write_text(json.dumps(result))
        (d / "lead-input.json").write_bytes(b"{}")
        events = [
            dict(type="input", file="lead-input.json", packet_hash=hashlib.sha256(b"{}").hexdigest()),
            dict(type="isolation", thread_id_hash=key, ephemeral=True, parentless=True,
                 isolated_dynamic_tools=True, network_access=False, environment_count=0,
                 inherited_instruction_count=0, reasoning_effort=p["effort"], model="fixture"),
        ]
        (d / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
        report.write(d / "workers.csv", [dict(input_tokens=tokens, output_tokens=10)])

    def rows(self, name):
        return report.table(self.out / (name + ".csv"))

    def test_full_matrix_keeps_v1_and_v15_separate(self):
        for key, row in self.plan.items():
            self.attempt(key, 150 if row["method"] == "v15" else 100)
        report.collect(self.base, self.out)
        self.assertEqual(len(self.rows("raw_results")), 100)
        groups = self.rows("held_out_summary")
        self.assertEqual(len(groups), 48)
        for method, mean in [("v1", "100"), ("v15", "150")]:
            matched = [g for g in groups if g["method"] == method]
            self.assertEqual(len(matched), 8)
            self.assertTrue(all(g["started"] == "2" and g["team_input_tokens_mean"] == mean
                                for g in matched))
        pairs = [p for p in self.rows("comparisons") if self.plan[p["attempt_id"]]["method"] == "v15"]
        for label, count in [("vs_plain", 16), ("vs_same_setup_codex", 8)]:
            paired = [p for p in pairs if p["comparison"] == label]
            self.assertEqual(len(paired), count)
            self.assertTrue(all(p["team_input_tokens"] == "50" for p in paired))
        self.assertEqual(self.rows("audit_flags"), [])

    def test_held_out_failures_and_matched_differences(self):
        self.attempt("C1-medium-original-default-codex-1", 999)
        self.attempt(PLAIN, 100, cached_input_tokens=50)
        self.attempt("R2-medium-original-default-codex", 200, "wall_limit")
        self.attempt("R1-high-original-default-codex", 110)
        self.attempt("R1-medium-original-early-codex", 120)
        self.attempt(GUIDED, 130)
        self.attempt(METHOD, 140, "did_not_pass")
        report.collect(self.base, self.out)
        groups = self.rows("held_out_summary")
        self.assertEqual(len(groups), 5)
        group, = [g for g in groups if g["started"] == "2"]
        self.assertEqual((group["eligible"], group["passed_total"], group["passed_mean"]), ("2", "1", "0.5"))
        self.assertEqual((group["team_input_tokens_total"], group["team_input_tokens_mean"]), ("300", "150"))
        self.assertEqual((group["cached_input_tokens_n"], group["cached_input_tokens_mean"]), ("1", "50"))
        self.assertEqual((group["helper_peak_input_tokens_n"], group["helper_peak_input_tokens_total"]), ("0", ""))
        pairs = self.rows("comparisons")
        self.assertCountEqual([(p["comparison"], p["team_input_tokens"], p["passed"]) for p in pairs], [
            ("high_minus_medium", "10", "0"), ("early_minus_default", "20", "0"),
            ("guided_minus_original", "30", "0"), ("vs_plain", "30", "0"),
            ("vs_plain", "40", "-1"), ("vs_same_setup_codex", "10", "-1")])
        self.assertEqual(self.rows("audit_flags"), [])

    def test_incomplete_ineligible_and_incompatible_records(self):
        self.attempt(PLAIN, 100)
        self.attempt("R2-medium-original-default-codex", 200, None)
        self.attempt(GUIDED, 130, protocol_deviation="incomplete_usage")
        self.attempt(METHOD, 140, image="different")
        self.attempt("R1-high-original-default-codex", 110)
        (self.base / "R1-high-original-default-codex" / "workers.csv").unlink()
        report.collect(self.base, self.out)
        raw = self.rows("raw_results")
        self.assertEqual(len(raw), 5)
        self.assertEqual([r["attempt_id"] for r in raw if r["eligible"] == "True"], [PLAIN, METHOD])
        self.assertEqual(self.rows("comparisons"), [])
        self.assertEqual(len(self.rows("audit_flags")), 4)
        group, = [g for g in self.rows("held_out_summary") if g["started"] == "2"]
        self.assertEqual((group["eligible"], group["team_input_tokens_mean"]), ("1", "100"))

    def test_incomplete_manifest_cannot_supply_a_control(self):
        self.attempt(PLAIN, 100)
        self.attempt(GUIDED, 120)
        path = self.base / PLAIN / "manifest.json"
        manifest = report.load(path)
        del manifest["hashes"]["fixture"]
        path.write_text(json.dumps(manifest))
        report.collect(self.base, self.out)
        self.assertEqual(self.rows("comparisons"), [])
        self.assertEqual([r["attempt_id"] for r in self.rows("audit_flags")], [PLAIN])
        self.assertEqual([r["attempt_id"] for r in self.rows("raw_results") if r["eligible"] == "True"], [GUIDED])

    def test_calibration_alone_never_enters_held_out_results(self):
        self.attempt("C1-medium-original-default-codex-1", 100)
        self.attempt("C1-high-original-default-codex-1", 120, "wall_limit")
        report.collect(self.base, self.out)
        self.assertEqual([r["calibration_qualified"] for r in self.rows("raw_results")], ["True", "False"])
        self.assertEqual(self.rows("held_out_summary"), [])
        self.assertEqual(self.rows("comparisons"), [])


if __name__ == "__main__":
    unittest.main()
