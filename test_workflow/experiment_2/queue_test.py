"""Offline scheduler tests. All children and live checks are simulated."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

if __package__:
    from . import queue as q
else:
    import importlib.util
    spec = importlib.util.spec_from_file_location("release_queue", Path(__file__).with_name("queue.py"))
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.pending = q.plan("calibration")
        self.log = []
        self.sent = []
        self.tick = 0

    def record(self, event, **kw):
        self.log.append((event, kw))

    def step(self, seconds):
        self.tick += seconds

    def drive(self, statuses, bad=False):
        def launch(key):
            i = len(self.sent)
            self.sent.append(key)
            return SimpleNamespace(pid=i, poll=lambda: statuses[i])

        def inspect(row):
            if bad:
                raise ValueError("Bad result")
            return dict(status="verified")

        return q.drive(self.pending, 2, launch, inspect, self.record, pause=self.step, clock=lambda: self.tick)

    def test_two_lanes_and_no_duplicates(self):
        self.assertEqual(len(q.plan("held_out")), 96)
        self.assertEqual(len(self.drive([0]*4)), 4)
        self.assertEqual(len(set(self.sent)), 4)
        self.assertEqual(self.log[-1][1]["peak_concurrency"], 2)
        self.assertEqual(self.log[-1][1]["completed_per_hour"], 7200)

    def test_error_stops_admissions_and_drains_running(self):
        with self.assertRaises(ValueError):
            self.drive([0, 1, 0, 0])
        self.assertEqual(len(self.sent), 2)
        self.assertEqual(self.log[-1][1]["completed"], 1)
        self.assertEqual(len(self.log[-1][1]["unlaunched"]), 2)

    def test_invalid_evidence_stops_queue(self):
        with self.assertRaises(ValueError):
            self.drive([0]*4, bad=True)
        self.assertEqual(len(self.sent), 2)

    def test_valid_delivery_and_duplicate_session_detection(self):
        row = self.pending[0]
        key = row["attempt_id"]
        hashes = dict.fromkeys((*q.report.COMMON_HASHES, "map", "research"), "fixture")
        control = dict(signatures={key: hashes}, image="image", public=["a"], hidden=["b"])
        meta = dict(model=q.MODEL, hashes=hashes, runId=key, image="image", cli="cli", host="win32",
                    trigger=None, effort=row["effort"], limits={}, row=dict(row, replicate=1))
        result = dict(run_id=key, attempt_id=key, status="verified", root_map_loaded=False, one_shot_pass=True,
                      started_at_utc="start", ended_at_utc="end", pressure={"meets": True, "peak": .5},
                      requests_seen=4, owner_interventions=0, helpers_launched=0, wall_ms=1000,
                      main_peak_input_tokens=500, main_window_tokens=1000, team_input_tokens=700, team_output_tokens=50)
        events = [dict(type="run_start"), dict(type="input", file="lead-input.json",
                  packet_hash=hashlib.sha256(b"{}").hexdigest()), dict(type="isolation", thread_id_hash="token",
                  ephemeral=True, parentless=True, isolated_dynamic_tools=True, network_access=False, environment_count=0,
                  inherited_instruction_count=0, model=q.MODEL, reasoning_effort=row["effort"]), dict(type="run_end")]
        grade = dict(image="image", phases=[{"checks": [{"check_id": c}]} for c in ("a","b")])
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            d = base / key
            d.mkdir()
            for name, payload in [("manifest",meta), ("result",result), ("evaluation",grade), ("lead-input",{})]:
                (d / (name+".json")).write_text(json.dumps(payload))
            q.report.write(d / "workers.csv", [dict(input_tokens=700, output_tokens=50)])
            (d / "events.jsonl").write_text("".join(json.dumps(dict(e, run_id=key))+"\n" for e in events))
            seen = set()
            self.assertEqual(q.inspect_run(base, row, control, seen)["session_ms"], 1000)
            with self.assertRaisesRegex(ValueError, "isolation"):
                q.inspect_run(base, row, control, seen)
            (d / "evaluation.json").unlink()
            with self.assertRaises(FileNotFoundError):
                q.inspect_run(base, row, control, set())

    def test_no_live_launch_without_verified_calibration(self):
        ctl = dict(image="test", public=["public"], hidden=["hidden"], negative=1,
                   signatures={r["attempt_id"]: "fixture" for r in self.pending + q.plan("held_out")})
        with tempfile.TemporaryDirectory() as tmp, patch.object(q.shutil, "which", return_value="node"), \
             patch.object(q.subprocess, "Popen") as popen, patch.object(q.report, "load",
                   side_effect=lambda p: dict(ctl, mission=p.parent.name)), \
             patch.object(q, "inspect_run", return_value={"pressure": {"meets": False}}):
            root = Path(tmp).resolve()
            with self.assertRaisesRegex(ValueError, "Calibration missed"):
                q.run("held_out", root, root, Path(__file__), 4)
            (root / ("model-"+q.MODEL) / self.pending[1]["attempt_id"]).mkdir()
            with self.assertRaisesRegex(ValueError, "Existing assignment"):
                q.run("calibration", root, root, Path(__file__), 4)
            with self.assertRaisesRegex(ValueError, "concurrency"):
                q.run("held_out", root, root, Path(__file__), 96)
            popen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
