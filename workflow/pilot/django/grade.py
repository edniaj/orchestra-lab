"""Offline Django trial replay. Only pristine restorations and reviewed lines may run."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PIN = "47fe39af56ecd0ad73b9c7562511015e96b91b80"
LEADS = ("codex", "ryan", "ours", "dex", "pstack")
TASKS = {"forms": ["forms"], "orm": ["orm"], "joint": ["forms", "orm"]}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(obj):
    # Same order and representation as run.mjs / JSON.stringify for case files.
    return sha(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode())


def checkout(repo):
    def git(*args):
        return subprocess.check_output([
            "git", "--no-optional-locks", "--no-replace-objects", "-C", repo,
            "-c", "core.autocrlf=false", *args,
        ])

    if git("rev-parse", "HEAD").decode().strip() != PIN:
        raise ValueError("Wrong Django revision")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Django has tracked modifications")
    # Ignore untracked files, local packages, bytecode and working-tree line endings.
    data = git("archive", "--format=zip", PIN, "django", "tests")
    return zipfile.ZipFile(io.BytesIO(data))


def unique_fields(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate JSON field")
    return obj


def edits(items, sources, count=None):
    """Validate before using a model-provided string as a lookup key."""
    if not isinstance(items, list) or (count is not None and len(items) != count):
        raise ValueError("Wrong number of edits or missing array")
    patch = {}
    for item in items:
        if not isinstance(item, dict) or set(item) != {"file", "line", "replacement"}:
            raise ValueError("Expected just file, line and replacement")
        path, n, text = item["file"], item["line"], item["replacement"]
        if not isinstance(path, str) or path not in sources:
            raise ValueError("Not a tracked Django Python source file")
        if type(n) is not int or not 1 <= n <= len(sources[path]):
            raise ValueError("Invalid one-based line")
        if (path, n) in patch:
            raise ValueError("Duplicate file and line")
        if not isinstance(text, str) or not text.strip() or not text.expandtabs().isprintable():
            raise ValueError("Expected a nonempty single line")
        old = sources[path][n - 1]
        prefix = old[:len(old) - len(old.lstrip(" \t"))]
        patch[path, n] = prefix + text.lstrip(" \t")
    return patch


def parse(reply, sources, count):
    if not isinstance(reply, str):
        raise ValueError("Expected a textual reply")
    text = reply.strip()
    fence = re.fullmatch(r"`{3}(?:json)?\s*(.*?)\s*`{3}", text, re.I | re.S)
    if fence:
        text = fence[1]
    return edits(json.loads(text, object_pairs_hook=unique_fields), sources, count)


def rows(patch):
    return [{"file": p, "line": i, "replacement": v} for (p, i), v in sorted(patch.items())]


def command(root, *args):
    env = dict(os.environ, PYTHONPATH=str(root), PYTHONNOUSERSITE="1",
               PYTHONIOENCODING="utf-8", NO_COLOR="1")
    env.pop("DJANGO_SETTINGS_MODULE", None)
    try:
        ret = subprocess.run(
            [sys.executable, "-B", *args], cwd=root, env=env, capture_output=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
        return ret.returncode, ret.stdout, ret.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Timed out"


def native(root, suite):
    code, out, err = command(root, "tests/runtests.py", *suite, "--parallel", "1", "--verbosity", "0")
    log = err + "\n" + out
    run = re.search(r"^Ran (\d+) tests? in ", log, re.M)
    end = re.search(r"^(OK|FAILED)(?: \((.*)\))?$", log, re.M)
    if not run or not end:
        return {"ok": False, "exit": code, "diagnostic": log.strip()[-800:]}
    counts = dict(re.findall(r"(skipped|failures|errors)=(\d+)", end[2] or ""))
    result = {k: int(counts.get(k, 0)) for k in ("skipped", "failures", "errors")}
    failures = re.findall(r"^(?:FAIL|ERROR): \S+ \(([^()\n]+)\)", log, re.M)
    return dict(result, tests=int(run[1]), exit=code, ok=code == 0 and end[1] == "OK",
                examples=sorted(set(failures)))


def acceptance(root, task):
    code, out, err = command(root, HERE / "acceptance.py", "--task", task)
    try:
        result = json.loads(out.splitlines()[-1])
        ok = code == 0 and result["passed"] == result["total"] > 0 and not result["failed"]
        return dict(result, exit=code, ok=ok)
    except (IndexError, ValueError, KeyError, TypeError):
        return {"ok": False, "exit": code, "diagnostic": (err + out).strip()[-800:]}


class Replay:
    """Use pristine bytes for every changed file. Run only trusted variants."""

    def __init__(self, root, archive, cases):
        self.root = root
        self.sources = {
            name: archive.read(name).decode("utf-8").splitlines(keepends=True)
            for name in archive.namelist() if name.startswith("django/") and name.endswith(".py")
        }
        self.cases = cases
        self.cache = {}
        self.controls = {}
        self.pending = set()
        for case in cases.values():
            if len(case["edits"]) != 2:
                raise ValueError("Expected two registered defects per ticket")
            for e in case["edits"]:
                src = self.sources[e["file"]][e["line"] - 1].rstrip("\r\n")
                if src != e["original"] or src == e["broken"]:
                    raise ValueError("Case does not match the pinned source")

    def run_checks(self, task, patch):
        # Hash the effective delta from the pinned Git tree, including untouched defects.
        changed = {k: v for k, v in patch.items()
                   if v != self.sources[k[0]][k[1] - 1].rstrip("\r\n")}
        key = digest([PIN, task, rows(changed)])
        if key in self.cache:
            return dict(self.cache[key], cached=True)
        files = {p: self.sources[p].copy() for p, _ in changed}
        for (p, n), text in changed.items():
            original = files[p][n - 1]
            files[p][n - 1] = text + original[len(original.rstrip("\r\n")):]
        try:
            for p, lines in files.items():
                (self.root / p).write_bytes("".join(lines).encode())
            result = dict(hash=key, native=native(self.root, self.controls[task]["suite"]),
                          acceptance=acceptance(self.root, task))
        finally:
            for p in files:
                (self.root / p).write_bytes("".join(self.sources[p]).encode())
        self.cache[key] = result
        return dict(result, cached=False)

    def setup(self, task):
        tickets = [self.cases[t] for t in TASKS[task]]
        defects = [e for t in tickets for e in t["edits"]]
        broken = {(e["file"], e["line"]): e["broken"] for e in defects}
        if len(broken) != 2 * len(tickets):
            raise ValueError("Duplicate registered locations")
        if task not in self.controls:
            control = self.controls[task] = {"suite": [s for t in tickets for s in t["suite"]]}
            control["clean"] = self.run_checks(task, {})
            control["broken"] = self.run_checks(task, broken)
            for state in ("clean", "broken"):
                expected = {k: sum(t[state].get(k, 0) for t in tickets)
                            for k in ("tests", "skipped", "failures", "errors")}
                expected["examples"] = sorted(e for t in tickets for e in t[state].get("examples", []))
                observed = control[state]["native"]
                if (any(observed.get(k) != v for k, v in expected.items())
                        or observed["exit"] != int(state == "broken")):
                    raise ValueError(f"{task} {state} native control mismatch: {observed}")
            good, bad = (control[s]["acceptance"] for s in ("clean", "broken"))
            if not good["ok"] or not bad.get("failed") or bad.get("total") != good["total"]:
                raise ValueError(f"{task} supplemental control mismatch: {good} / {bad}")
        return broken

    def lead(self, heading, turns, broken, approvals):
        task = heading["task"]
        result = dict(heading, status="missing", exact=0, total=len(broken), edits=[], review=[],
                      native=None, acceptance=None, hash=None, cached=False, correct=False)
        patch = {}
        if turns:
            try:
                if len(turns) != 1:
                    raise ValueError("Duplicate lead turn")
                patch = parse(turns[0].get("reply"), self.sources, len(broken))
            except (ValueError, RecursionError) as exc:
                result.update(status="invalid", reason=str(exc))
        originals = {k: self.sources[k[0]][k[1] - 1].rstrip("\r\n") for k in broken}
        result["defects"] = [
            {"file": p, "line": i, "exact": patch.get((p, i)) == line}
            for (p, i), line in originals.items()
        ]
        if not patch:
            return result
        result["edits"] = rows(patch)
        result["exact"] = sum(d["exact"] for d in result["defects"])
        pending = {k: v for k, v in patch.items()
                   if originals.get(k) != v and (k, v) not in approvals}
        if pending:
            self.pending.update(pending.items())
            result.update(status="review", review=rows(pending))
            return result
        result["status"] = "exact" if result["exact"] == len(broken) else "approved"
        result.update(self.run_checks(task, broken | patch))
        clean = self.controls[task]["clean"]
        check = result["native"]
        result["correct"] = (
            heading["exit"] == 0 and check["ok"] and result["acceptance"]["ok"]
            and all(check[k] == clean["native"][k] for k in ("tests", "skipped"))
            and result["acceptance"]["total"] == clean["acceptance"]["total"]
        )
        return result

    def grade(self, record, approvals):
        results = []
        signatures = {k: digest(case) for k, case in self.cases.items()}
        for run in record["runs"]:
            events = run["events"]
            trial, = [e for e in events if e["type"] == "trial"]
            task = trial["task"]
            expected = [signatures[t] for t in TASKS[task]]
            if trial.get("pin", PIN) != PIN or trial.get("caseHashes", expected) != expected:
                raise ValueError("Trial revision or fixture signatures disagree")
            broken = self.setup(task)
            for role in LEADS:
                turns = [e for e in events if e["type"] == "turn" and e["role"] == role]
                heading = dict(id=run["id"], exit=run["exit"], task=task,
                               condition=trial["condition"], role=role)
                results.append(self.lead(heading, turns, broken, approvals))
        review = [rows({k: v})[0] for k, v in sorted(self.pending)]
        return dict(pin=PIN, caseSha256=signatures, controls=self.controls, results=results,
                    review=review, distinctChecks=len(self.cache))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("repo", "record", "out", "approved"):
        parser.add_argument("--" + key, type=Path, required=key != "approved")
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(args.repo.resolve()):
        parser.error("Keep the report outside the Django checkout")
    record = args.record.read_bytes()
    approved = args.approved.read_bytes() if args.approved else b"[]"
    cases = {k: json.loads((HERE / f"{k}.json").read_bytes()) for k in ("forms", "orm")}
    with checkout(args.repo) as archive, tempfile.TemporaryDirectory(prefix="dj-replay-") as temp:
        archive.extractall(temp)
        grader = Replay(Path(temp), archive, cases)
        # Several separately reviewed alternatives can target the same source line.
        allow = json.loads(approved, object_pairs_hook=unique_fields)
        if not isinstance(allow, list):
            parser.error("Expected --approved to contain a JSON array")
        approvals = set()
        for item in allow:
            approvals.update(edits([item], grader.sources).items())
        report = grader.grade(json.loads(record, object_pairs_hook=unique_fields), approvals)
    report.update(recordSha256=sha(record), approvalsSha256=sha(approved) if args.approved else None,
                  acceptanceSha256=sha((HERE / "acceptance.py").read_bytes()),
                  graderSha256=sha(Path(__file__).read_bytes()))
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
