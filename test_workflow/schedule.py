"""Run approved waves on the Mac host. The four lanes never share a checkout."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "runner" / "run.mjs"
VALID = {"verified", "did_not_pass", "no_submission", "input_token_limit", "output_token_limit", "wall_limit"}
LANES = [(s, c) for s in ("original", "guided") for c in ("default_compaction", "early_compaction")]


def stamp():
    return datetime.now(timezone.utc).isoformat()


def load(file):
    return json.loads(file.read_text(encoding="utf-8"))


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def validate(folder, row, seen):
    files = list(folder.glob("*/summary.json"))
    require(len(files) == 1, f"{folder.name}: missing or multiple summaries")
    run = files[0].parent
    summary = load(files[0])
    manifest = load(run / "manifest.json")
    require(manifest["row"] == row and summary["run_id"] == run.name, "Run ID/assignment mismatch")
    require(summary["status"] in VALID and not summary["protocol_deviation"],
            f"{folder.name}: {summary['status']} {summary['protocol_deviation']}")
    require(not manifest.get("lost_usage_fields"), "Missing usage")
    workers = list(csv.DictReader((run / "workers.csv").open(encoding="utf-8")))
    events = [json.loads(line) for line in (run / "events.jsonl").read_text().splitlines()]
    isolation = [e for e in events if e["type"] == "isolation"]
    require(len(isolation) == len(workers) > 0, "Missing isolation acknowledgment")
    require({e["worker_id"] for e in isolation} == {w["worker_id"] for w in workers}, "Worker mismatch")
    for e in isolation:
        key = e["thread_id_hash"]
        require(key not in seen and e["parentless"] and e["ephemeral"] and e["isolated_dynamic_tools"]
                and not e["network_access"] and not e["environment_count"]
                and not e["inherited_instruction_count"], "Thread reuse or inherited environment")
        seen.add(key)
    guide = row["repo_setup"] == "guided"
    threshold = "18500" if row["compaction"] == "early_compaction" else ""
    for w in workers:
        require(w["requested_trigger_tokens"] == threshold and w["root_map_loaded"] == str(guide).lower(),
                "Worker setup mismatch")
        require(all(w[k] for k in ("window_tokens","input_tokens","output_tokens","peak_input_tokens")),
                "Incomplete worker counters")
    require(sum(int(w["input_tokens"]) for w in workers) == summary["team_input_tokens"], "Input accounting")
    require(sum(int(w["output_tokens"]) for w in workers) == summary["team_output_tokens"], "Output accounting")
    restart = row["mission"] == "M4" or row["method"] == "dex"
    require(summary["handoffs"] == int(restart), "Missing or extra lead handoff")
    require(sum(w["role"] == "lead" for w in workers) == 1 + int(restart), "Unexpected number of leads")
    if summary["status"] in ("verified", "did_not_pass"):
        grade = load(run / "evaluation/result.json")
        require(grade["status"] != "incomplete" and any(p["phase"] == "hidden" for p in grade["phases"]),
                "Missing independent grade")
    return summary


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--controls", required=True, type=Path)
    parser.add_argument("--python", required=True)
    parser.add_argument("--codex", required=True)
    parser.add_argument("--live-pilot", action="store_true", required=True)
    parser.add_argument("--continue-if-valid", action="store_true")
    args = parser.parse_args()
    base = args.evidence.resolve()
    rows = list(csv.DictReader((ROOT / "matrix.csv").open(encoding="utf-8-sig")))
    require(len(rows) == len({r["attempt_id"] for r in rows}) == 80, "Matrix incomplete")
    seen = set()
    def record(kind, **fields):
        entry = {"at": stamp(), "type": kind, **fields}
        print(json.dumps(entry), flush=True)
        with (base / "schedule.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def wave(name, selected):
        directory = base / name
        directory.mkdir(exist_ok=True)
        queues = {lane:[r for r in selected if (r["repo_setup"],r["compaction"]) == lane] for lane in LANES}
        require(all(len(q) == len(selected)//4 for q in queues.values()), "Lane imbalance")
        live = {}
        completed = {}
        while len(completed) < len(selected):
            for lane, queue in queues.items():
                if not queue:
                    continue
                row = queue[0]
                key = row["attempt_id"]
                folder = directory / key
                pid_file = directory / (key + ".pid")
                log = directory / (key + ".log")
                if key in live:
                    process = live[key]
                    if process.poll() is None:
                        continue
                    del live[key]
                elif pid_file.exists():
                    if not (folder / "raw_results.csv").exists() and alive(int(pid_file.read_text())):
                        continue
                elif not folder.exists() and not log.exists():
                    command = ["node", str(RUN), "--live", "--attempt", key, "--model", "gpt-6.3-astra",
                               "--effort", "high", "--controls", str(args.controls.resolve()),
                               "--image", "macos-native", "--python", args.python, "--codex", args.codex,
                               "--out", str(folder)]
                    with log.open("xb") as stream:
                        process = subprocess.Popen(command, cwd=ROOT.parent, stdin=subprocess.DEVNULL,
                                                   stdout=stream, stderr=subprocess.STDOUT)
                    pid_file.write_text(str(process.pid))
                    live[key] = process
                    record("start", wave=name, attempt=key, pid=process.pid, concurrent=list(live))
                    continue
                result = validate(folder,row,seen)
                completed[key] = result
                queue.pop(0)
                record("complete", wave=name, attempt=key, status=result["status"], count=len(completed))
            if len(completed) < len(selected):
                time.sleep(3)
        return list(completed.values())

    pilot = wave("wave1", [r for r in rows if r["mission"] == "M4"])
    require(len(pilot) == 20 and all(r["handoffs"] == 1 for r in pilot), "M4 pilot incomplete")
    require(any(r["max_parallel_helpers"] > 1 for r in pilot), "No actual parallel work observed")
    require(any(r["team_compactions"] > 0 and r["compaction"] == "early_compaction" for r in pilot),
            "No completed early compactions observed")
    require(any(r["status"] == "verified" for r in pilot), "No successes, review calibration and failures")
    require(sum(r["status"] in ("verified","did_not_pass") for r in pilot) >= 16,
            "Too few graded submissions, review budgets and setup")
    record("wave1_validated", workers=len(seen))
    if args.continue_if_valid:
        wave("wave2", [r for r in rows if r["mission"] != "M4"])
        record("study_complete", workers=len(seen))


if __name__ == "__main__":
    main()
