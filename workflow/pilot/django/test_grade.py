"""Run with python -B -m unittest discover -s workflow/pilot/django."""

import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import grade


class GradeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        archive = zipfile.ZipFile(io.BytesIO(), "w")
        self.addCleanup(archive.close)
        self.fixes = []
        defects = []
        for name in ("a", "b"):
            path = f"django/{name}.py"
            archive.writestr(path, f"if True:\n    {name} = 1\n")
            self.fixes.append(dict(file=path, line=2, replacement=f"{name} = 1"))
            defects.append(dict(file=path, line=2, original=f"    {name} = 1", broken=f"    {name} = 0"))
        archive.writestr("tests/runtests.py", "raise AssertionError\n")
        archive.extractall(self.root)
        self.replay = grade.Replay(self.root, archive, {"forms": {"edits": defects}})
        self.broken = {(e["file"], e["line"]): e["broken"] for e in defects}
        self.good = dict(native=dict(ok=True, tests=2, skipped=1), acceptance=dict(ok=True, total=3))
        self.replay.controls["forms"] = {"suite": ["forms_tests"], "clean": self.good}

    def lead(self, items, allow=()):
        reply = items if isinstance(items, str) else json.dumps(items)
        return self.replay.lead({"task": "forms", "exit": 0}, [{"reply": reply}], self.broken, allow)

    def test_reject_bad_shapes_and_paths_before_native_execution(self):
        a, b = self.fixes
        invalid = [
            [], [a], [a, a], [a, b, b], [a, None], [a, dict(b, extra=1)],
            [a, dict(b, file="../django/b.py")], [a, dict(b, file="tests/runtests.py")],
            [a, dict(b, file="C:/django/b.py")], [a, dict(b, file="django/../red.py")],
            [a, dict(b, line=True)], [a, dict(b, line=2.0)], [a, dict(b, line=-1)],
            [a, dict(b, line=3)], [a, dict(b, replacement=False)],
            [a, dict(b, replacement=" ")], [a, dict(b, replacement="x\rpass")],
            [a, dict(b, replacement="x\npass")], [a, dict(b, replacement="x\x00pass")],
            '[{"file":"django/a.py","file":"django/b.py"}]', json.dumps(self.fixes) + "\nextra",
        ]
        with patch.object(self.replay, "run_checks") as run:
            for items in invalid:
                with self.subTest(items=items):
                    self.assertEqual(self.lead(items)["status"], "invalid")
            run.assert_not_called()

    def test_same_line_is_held_without_exact_text_approval(self):
        a, b = self.fixes
        allow = set(grade.edits([dict(b, replacement="b = 2")], self.replay.sources).items())
        with patch.object(self.replay, "run_checks") as run:
            for text in ("b = 2; raise AssertionError", "b = (", "b = 3"):
                row = self.lead([a, dict(b, replacement=text)], allow)
                self.assertEqual(row["status"], "review")
                self.assertEqual(row["exact"], 1)
                self.assertIsNone(row["native"])
                self.assertFalse(row["correct"])
            run.assert_not_called()

    def test_approved_edits_still_require_passing_checks(self):
        a, b = self.fixes
        alt = dict(b, replacement="b = 2")
        allow = set(grade.edits([alt], self.replay.sources).items())
        with patch.object(self.replay, "run_checks", return_value=dict(
            self.good, acceptance=dict(ok=False, total=3)
        )) as run:
            row = self.lead([a, alt], allow)
            self.assertEqual(row["status"], "approved")
            self.assertFalse(row["correct"])
            self.assertEqual(run.call_args.args[1][("django/b.py", 2)], "    b = 2")

    def test_fenced_exact_is_deduplicated_against_clean(self):
        with patch.object(grade, "native", return_value=self.good["native"]) as run, \
                patch.object(grade, "acceptance", return_value=self.good["acceptance"]):
            clean = self.replay.run_checks("forms", {})
            row = self.lead("```json\n" + json.dumps(self.fixes[::-1]) + "\n```")
            self.assertEqual(row["status"], "exact")
            self.assertEqual(row["hash"], clean["hash"])
            self.assertTrue(row["correct"] and row["cached"])
            run.assert_called_once()

    def test_restore_even_if_runner_raises(self):
        path = self.root / "django/a.py"
        before = path.read_bytes()

        def fail(*args):
            self.assertIn(b"    a = 0", path.read_bytes())
            raise RuntimeError

        with patch.object(grade, "native", side_effect=fail), self.assertRaises(RuntimeError):
            self.replay.run_checks("forms", self.broken)
        self.assertEqual(path.read_bytes(), before)

    def test_missing_or_duplicate_lead_has_no_score(self):
        event = {"type": "trial", "task": "forms", "condition": "default"}
        lead = {"type": "turn", "role": "codex", "reply": json.dumps(self.fixes)}
        worker = dict(lead, role="east")
        run = {"id": "a", "events": [event, lead, lead, worker], "exit": 0}
        report = self.replay.grade({"runs": [run]}, set())
        self.assertEqual(len(report["results"]), 5)
        self.assertEqual([r["status"] for r in report["results"]], ["invalid"] + ["missing"] * 4)


if __name__ == "__main__":
    unittest.main()
