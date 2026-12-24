"""One explicit Experiment 2 cohort per invocation. Never relaunch an assignment."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

if __package__:
    from . import report
else:
    import report

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODEL = "gpt-6.3-astra"
MAX_LANES = 16


def require(condition, message):
    if not condition:
        raise ValueError(message)


def plan(cohort):
    rows = report.table(HERE / (cohort + ".csv"))
    expected = 4 if cohort == "calibration" else 96
    require(len(rows) == len({r["attempt_id"] for r in rows}) == expected, "Invalid assignment count")
    for r in rows:
        key = r["attempt_id"]
        require(r["cohort"] == cohort and key and key.replace("-", "").isalnum(), "Invalid assignment")
        require(r["mission"] in (("C1",) if cohort == "calibration" else ("R1", "R2")), "Unexpected case")
    return rows


def inspect_run(base, row, control, seen):
    """Recheck terminal evidence. The JS driver independently enforces the calibration gate."""
    folder = base / row["attempt_id"]
    meta = report.load(folder / "manifest.json")
    result = report.load(folder / "result.json")
    events = [json.loads(s) for s in (folder / "events.jsonl").read_bytes().splitlines()]
    require(meta["model"] == MODEL and meta["image"] == control["image"]
            and meta["hashes"] == control["signatures"][row["attempt_id"]], "Run drift")
    require(events[0]["type"] == "run_start" and events[-1]["type"] == "run_end"
            and all(e["run_id"] == meta["runId"] for e in events), "Incomplete events")
    issues = report.audit(folder, row, meta, result, events, seen)
    require(not issues, "Audit flags " + ", ".join(issues))
    require(result["status"] in ("verified", "did_not_pass"), "Stopped with " + result["status"])
    require(result["requests_seen"] == 4 and result["owner_interventions"] == 0, "Incomplete delivery")
    evaluation = report.load(folder / "evaluation.json")
    require(len(evaluation["phases"]) == 2 and evaluation["image"] == control["image"], "Incomplete grading")
    for name, phase in zip(("public", "hidden"), evaluation["phases"]):
        actual = [c["check_id"] for c in phase["checks"]]
        require(all(actual.count(k) == 1 for k in control[name]), "Incomplete " + name + " checks")
    require(result["wall_ms"] > 0 and result["main_window_tokens"] > 0
            and result["main_peak_input_tokens"] > 0 and result["team_input_tokens"] > 0,
            "Missing time or usage")
    pressure = result["pressure"]
    require(isinstance(pressure["meets"], bool) and pressure["peak"] is not None, "Missing pressure data")
    return dict(status=result["status"], run_id=result["run_id"], pressure=pressure,
                session_ms=result["wall_ms"], started=result["started_at_utc"], ended=result["ended_at_utc"],
                peak=result["main_peak_input_tokens"], team_input=result["team_input_tokens"],
                team_output=result["team_output_tokens"], helpers=result["helpers_launched"])


def drive(rows, lanes, spawn, inspect, log, *, pause=time.sleep, clock=time.monotonic):
    """Stop admitting work on first problem. Let every already-started worker preserve its evidence."""
    pending = list(rows)
    active = {}
    finished = []
    errors = 0
    start = clock()
    high_water = 0
    while active or (pending and not errors):
        # Reap the full set of signalled children before admitting replacements.
        for key, (proc, row, began) in list(active.items()):
            code = proc.poll()
            if code is None:
                continue
            del active[key]
            duration = round((clock() - began) * 1000)
            try:
                require(code == 0, "Driver exit " + str(code))
                details = inspect(row)
                finished.append(details)
                log("complete", assignment=key, elapsed_ms=duration, **details)
            except Exception as exc:
                errors += 1
                log("blocked", assignment=key, elapsed_ms=duration, reason=str(exc)[:350])
        while not errors and pending and len(active) < lanes:
            row = pending.pop(0)
            key = row["attempt_id"]
            began = clock()
            try:
                proc = spawn(key)
            except Exception as exc:
                errors += 1
                log("blocked", assignment=key, reason=str(exc)[:350])
                break
            active[key] = (proc, row, began)
            high_water = max(high_water, len(active))
            log("start", assignment=key, pid=proc.pid, concurrent=len(active))
        if active:
            pause(1)
    seconds = max(.001, clock() - start)
    verified = sum(d["status"] == "verified" for d in finished)
    log("summary", completed=len(finished), verified=verified, errors=errors,
        unlaunched=[r["attempt_id"] for r in pending], peak_concurrency=high_water,
        elapsed_seconds=round(seconds, 3), completed_per_hour=round(3600 * len(finished) / seconds, 2),
        verified_per_hour=round(3600 * verified / seconds, 2))
    require(not errors, "Investigate blocked assignments before any further work")
    return finished


def run(cohort, out, receipts, codex, lanes):
    require(1 <= lanes <= (4 if cohort == "calibration" else MAX_LANES), "Invalid concurrency")
    require(out.is_dir() and not out.is_relative_to(REPO), "Use an existing output base outside the repo")
    node = shutil.which("node")
    require(codex.is_file() and node, "Node and Codex are required")
    base = out / ("model-" + MODEL)
    base.mkdir(exist_ok=True)
    require(base.resolve().parent == out, "Expected a dedicated model directory")
    rows = plan(cohort)
    prior = plan("calibration") if cohort == "held_out" else []
    controls = {case: report.load(receipts / case / "controls.json")
                for case in {r["mission"] for r in rows + prior}}
    for r in rows + prior:
        c = controls[r["mission"]]
        require(c["mission"] == r["mission"] and c["signatures"][r["attempt_id"]] and
                c["image"] and c["public"] and c["hidden"] and c["negative"] > 0, "Invalid controls")
    require(not any((base / r["attempt_id"]).exists() for r in rows), "Existing assignment, no retry")
    seen = set()

    def inspect(r):
        return inspect_run(base, r, controls[r["mission"]], seen)

    for r in prior:
        require(inspect(r)["pressure"]["meets"], "Calibration missed for " + r["attempt_id"])
    # Atomic, persistent single-cohort lock. Keep even a failed start for inspection.
    logdir = base / ("queue-" + cohort)
    logdir.mkdir()

    def log(event, **details):
        record = dict(at=datetime.now(timezone.utc).isoformat(), event=event, **details)
        with (logdir / "schedule.jsonl").open("a", encoding="utf8") as file:
            file.write(json.dumps(record) + "\n")

    def spawn(key):
        require(not (base / key).exists(), "Assignment already exists")
        cmd = [node, str(HERE / "run.mjs"), "--live", key, "--out", str(out),
               "--receipts", str(receipts), "--codex", str(codex), "--model", MODEL]
        with (logdir / (key + ".log")).open("xb") as stream:
            return subprocess.Popen(cmd, cwd=REPO, stdin=subprocess.DEVNULL, stdout=stream,
                                    stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    log("queue", pid=os.getpid(), cohort=cohort, lanes=lanes, model=MODEL, assignments=len(rows))
    done = drive(rows, lanes, spawn, inspect, log)
    if cohort == "calibration":
        qualified = len(done) == 4 and all(d["pressure"]["meets"] for d in done)
        log("calibration_gate", qualified=qualified)
        require(qualified, "Calibration missed. Scored launches remain blocked.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", required=True, choices=["calibration", "held_out"])
    parser.add_argument("--lanes", type=int, default=4)
    for name in ("out", "receipts", "codex"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    try:
        run(args.cohort, args.out.resolve(), args.receipts.resolve(), args.codex.resolve(), args.lanes)
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
