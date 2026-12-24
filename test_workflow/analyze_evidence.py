"""Rebuild offline reports from the archived evidence, without any model calls."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from audit_wave import audit
import wave_report as report


def unpack(archive, dest, controls=False):
    with ZipFile(archive) as z:
        members = z.namelist()
        if len(set(members)) != len(members):
            raise ValueError(f"Duplicate path in {archive}")
        if not controls:
            hashes = {}
            for line in z.read("SHA256SUMS").decode().splitlines():
                digest, name = line.split("  ", 1)
                hashes[name] = digest
            if set(hashes) != set(members) - {"SHA256SUMS"}:
                raise ValueError(f"Unexpected archive contents in {archive}")
        for name in members:
            if name.endswith("/") or name == "SHA256SUMS":
                continue
            if controls and not name.startswith("evidence/controls3/"):
                continue
            path = dest / name
            if "\\" in name or ":" in name or ".." in Path(name).parts or not path.resolve().is_relative_to(dest.resolve()):
                raise ValueError(f"Unsafe path {name!r}")
            data = z.read(name)
            if not controls and hashlib.sha256(data).hexdigest() != hashes[name]:
                raise ValueError(f"Hash mismatch in {archive} on {name}")
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as f:
                f.write(data)


def seconds(timestamp):
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()


def ms_intervals(intervals):
    """Union of time intervals, so checks run concurrently count once."""
    total = end = 0
    for a, b in sorted(intervals):
        if b < a:
            raise ValueError("Negative interval")
        total += max(0, b - max(a, end))
        end = max(end, b)
    return total


def describe(p, events, workers):
    r = report.document(p / "summary.json")
    m = report.document(p / "manifest.json")
    elapsed = lambda a, b: round(1000 * (seconds(b) - seconds(a)))
    setup = elapsed(m["setup_started"], m["setup_completed"])
    startup = elapsed(m["setup_completed"], r["started_at_utc"])
    visible, pending = [], {}
    usage = defaultdict(list)
    compacts = []
    texts = set()
    direct_lines = 0
    for e in events:
        kind, worker = e["type"], e.get("worker_id")
        if kind == "check_start":
            pending[e["path"]] = e["elapsed_ms"]
        elif kind == "check_end":
            visible.append((pending.pop(e["path"]), e["elapsed_ms"]))
        elif kind == "source" and e["tool"] == "read_file" and e["status"] in ("ok","success","completed") and e["output_chars"] > 0:
            texts.add(e["path"])
            direct_lines += e["end_line"] - e["start_line"] + 1
        elif kind in ("usage", "compaction"):
            usage[worker].append(e)
    for w in workers:
        worker = w["worker_id"]
        track = usage[worker]
        requests = [e for e in track if e["type"] == "usage"]
        for metric in ("input_tokens", "output_tokens", "cached_input_tokens"):
            if w[metric] and sum(e[metric] for e in requests) != int(w[metric]):
                raise ValueError(f"Bad {metric} in {p.name} {worker}")
        if max(e["input_tokens"] for e in requests) != int(w["peak_input_tokens"]):
            raise ValueError(f"Bad peak in {p.name} {worker}")
        for i, e in enumerate(track):
            if e["type"] != "compaction":
                continue
            def nearest(seq):
                for item in seq:
                    if item["type"] == "compaction":
                        break
                    if item["input_tokens"]:
                        return item["input_tokens"]
                return None
            compacts.append(dict(attempt_id=r["attempt_id"], run_id=p.name, worker_id=worker,
                                 role=w["role"], event_no=e["event_no"], elapsed_ms=e["elapsed_ms"],
                                 previous_input=nearest(reversed(track[:i])), next_input=nearest(track[i+1:])))
    if len(compacts) != r["team_compactions"]:
        raise ValueError(f"Bad compaction count in {p.name}")
    check_ms = ms_intervals(visible) if not pending else None
    verification = r.get("verification_ms")
    unclassified = r["wall_ms"] - check_ms - (verification or 0) if check_ms is not None else None
    stats = dict(attempt_id=r["attempt_id"], run_id=p.name, mission=r["mission"], status=r["status"],
                 lane=r["repo_setup"] + "/" + r["compaction"], setup_started=m["setup_started"],
                 ended_at_utc=r["ended_at_utc"], setup_ms=setup, initialization_ms=startup,
                 wall_ms=r["wall_ms"], visible_check_ms=check_ms, verification_ms=verification,
                 other_wall_ms=unclassified, workers=len(workers), requests_reported=sum(
                 e["type"] == "usage" and e["input_tokens"] > 0 for e in events),
                 direct_files=len(texts), direct_lines=direct_lines, repeat_lines=r["repeat_lines"],
                 repeat_pct=round(100*r["repeat_lines"]/direct_lines, 3) if direct_lines and isinstance(r["repeat_lines"],int) else None,
                 lead_peak_pct=round(100*r["main_peak_input_tokens"]/r["main_window_tokens"],3))
    return stats, compacts


def throughput(rows):
    pilot = [r for r in rows if r["mission"] == "M4"]
    rest = [r for r in rows if r["mission"] != "M4"]
    if pilot and rest:
        first = min(seconds(r["setup_started"]) for r in rows)
        last = max(seconds(r["ended_at_utc"]) for r in rows)
        return ("# Two overlapping waves\n\n"
                f"{len(rows)} attempts in {(last-first)/60:.2f} minutes across two hosts. "
                "The waves overlap. Compare durations only within each mission.\n\n"
                + throughput(pilot) + "\n" + throughput(rest))
    host = "Mac" if pilot else "Windows PC with a Mac grader"
    start = min(seconds(r["setup_started"]) for r in rows)
    end = max(seconds(r["ended_at_utc"]) for r in rows)
    span = end - start
    occupied = sum(seconds(r["ended_at_utc"]) - seconds(r["setup_started"]) for r in rows)
    n = len(rows)
    successes = sum(r["status"] == "verified" for r in rows)
    lanes = defaultdict(list)
    for r in rows:
        lanes[r["lane"]].append(r)
    if len(lanes) != 4:
        raise ValueError("Expected all four lanes")
    for group in lanes.values():
        order = sorted(group, key=lambda x: x["setup_started"])
        if any(seconds(a["ended_at_utc"]) > seconds(b["setup_started"]) for a,b in zip(order, order[1:])):
            raise ValueError("Two assignments in the same lane overlap")
    lines = [
        "# Throughput at four concurrent assignments",
        "",
        f"The {host} finished {n} attempts in {span / 60:.2f} minutes. "
        f"That is **{3600 * n / span:.1f} attempts per hour** and **{3600 * successes / span:.1f} verified deliveries per hour**.",
        "",
        "The interval runs from the first setup timestamp to the last verdict, including gaps and the end of each wave. "
        "An assignment can have multiple research helpers. They share its budget.",
        "",
        "| Time per attempt | Mean seconds | Observations |",
        "| --- | ---: | ---: |",
    ]
    for label, field in (
        ("Prepare the repo and check prerequisites", "setup_ms"),
        ("Initialize before ticket release", "initialization_ms"),
        ("Visible check intervals, overlaps counted once", "visible_check_ms"),
        ("Independent grading when submitted", "verification_ms"),
        ("Remaining ticket time", "other_wall_ms"),
        ("Total from ticket release through verdict", "wall_ms"),
    ):
        times = [r[field] for r in rows if isinstance(r[field], (int,float))]
        if times:
            lines.append(f"| {label} | {mean(times)/1000:.2f} | {len(times)} |")
    lines += ["", f"The four slots were occupied for **{100 * occupied / (4*span):.1f}%** of their combined time. "
        f"At these observed durations, four fully occupied slots would average **{4*3600*n/occupied:.1f} attempts per hour**.",
        "", "This estimate holds job durations fixed. It cannot predict the throughput at eight slots. "
        "The remaining time includes remote model work, tool calls, network waits, handoffs and coordination. "
        "Some model work can overlap local checks. The logs cannot isolate server queue time or identify a hardware ceiling.",
        "", "## Context measurements", "",
        "The [per-attempt CSV](timing.csv) reports the largest input seen by a lead as a percentage of its own capacity. "
        "Direct lines count only file reads. Repetition counts later reads of the same lines at an identical revision across a team. "
        "Rechecks can be useful. The [compaction CSV](compactions.csv) lists the nearest positive usage readings "
        "in the same session around each completed compaction. Blanks indicate no corresponding observation. "
        "The lead handoff starts a fresh session and is tracked separately.",
        "", "Use the [raw results](raw_results.csv) for success, context, token and timing measures and the "
        "[audit](audit.csv) for the common checks. Team input includes cached tokens across multiple calls. "
        "Fact recall and irrelevant retrieval require separate review.", ""]
    return "\n".join(lines)


def analyze(controls, archives, out, selection=None):
    with TemporaryDirectory(prefix="study-") as temp:
        tmp = Path(temp)
        unpack(controls, tmp, controls=True)
        root = tmp / "runs"
        for archive in archives:
            name = archive.parent.name
            if name not in ("wave1", "wave2"):
                raise ValueError("Use wave1/evidence.zip or wave2/evidence.zip")
            unpack(archive, root / name)
        retained = {p["attempt_id"] for p in report.table(selection)} if selection else None
        report.main(root, out, retained)
        seen, audits, timings, compactions = set(), [], [], []
        combined = defaultdict(list)
        for path in sorted(root.glob("wave*/B*/*/summary.json")):
            p = path.parent
            audits.append(audit(p, tmp / "evidence/controls3", seen))
            events = [json.loads(x) for x in (p/"events.jsonl").read_text(encoding="utf-8").splitlines()]
            workers = report.table(p/"workers.csv")
            stats, changes = describe(p, events, workers)
            timings.append(stats)
            compactions.extend(changes)
            for table in ("workers","checks","source_calls","usage_events"):
                rows = workers if table == "workers" else report.table(p/(table+".csv"))
                if any(r["run_id"] != p.name for r in rows):
                    raise ValueError(f"Inconsistent {table} in {p}")
                combined[table].extend(dict(attempt_id=stats["attempt_id"], **r) for r in rows)
        for table, rows in (("audit",audits),("timing",timings),*combined.items()):
            fields = list(dict.fromkeys(k for r in rows for k in r))
            report.write_table(out / (table+".csv"),fields,rows)
        fields = "attempt_id run_id worker_id role event_no elapsed_ms previous_input next_input".split()
        report.write_table(out/"compactions.csv",fields,compactions)
        (out/"throughput.md").write_text(throughput(timings),encoding="utf-8")
        print(len(audits), "attempts,", len(seen), "threads,", len(compactions), "compactions")
        flags = [(r["attempt_id"],r["audit_flags"]) for r in audits if r["audit_flags"]]
        if flags:
            raise ValueError(f"Review common check flags {flags}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New report directory")
    parser.add_argument("archives", type=Path, nargs="+", help="Wave evidence.zip files")
    parser.add_argument("--controls", type=Path, default=Path(__file__).parent/"results/wave0/calibration.zip")
    parser.add_argument("--selection", type=Path, help="Retained matrix rows following the owner amendment")
    args = parser.parse_args()
    analyze(args.controls, args.archives, args.out, args.selection)
