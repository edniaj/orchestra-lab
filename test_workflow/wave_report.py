"""Combine scored launch directories offline. Run with BATCH_DIR OUTPUT_DIR.

BATCH_DIR contains matrix assignment directories, or wave1 and wave2 directories
with those children. Only read evaluator records. Never descend into checkouts.
"""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
COMPARISON = ("run_id attempt_id mission compaction comparison control_id "
              "control_run_id metric observed control difference").split()
METRICS = """
one_shot_pass main_peak_input_tokens helper_peak_input_tokens main_input_tokens
helper_input_tokens team_input_tokens main_output_tokens helper_output_tokens
team_output_tokens cached_input_tokens main_compactions helper_compactions
team_compactions handoffs helpers_launched max_parallel_helpers source_calls
repeat_lines lead_scout_overlap_lines first_patch_ms submission_ms verification_ms
wall_ms worker_ms
""".split()
TERMINAL = {"verified", "did_not_pass", "no_submission", "input_token_limit",
            "output_token_limit", "wall_limit"}
MATCH = ("hashes model effort trigger limits image baseInstructions node platform "
         "arch cpu host_memory_bytes cli python app_hash").split()
METHODS = ("codex", "v1", "ryan", "pstack", "dex")
NA = "—"


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def document(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}


def write_table(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def number(value):
    if value in ("true", "false"):
        return int(value == "true")
    return int(value) if str(value).isdecimal() else None


def diagnostics(folder):
    """Report meter flags and failing evaluator checks without copying log text."""
    issues = Counter()
    events = folder / "events.jsonl"
    if events.is_file():
        with events.open("rb") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        raise ValueError
                except ValueError:
                    issues["unreadable event"] += 1
                    continue
                if event.get("type") == "meter_issue":
                    issues[event.get("reason", "meter issue")] += 1
    failures = []
    grade = document(folder / "evaluation" / "result.json")
    for phase in grade.get("phases", []):
        for check in phase.get("checks", []):
            if check["check_status"] != "pass":
                failures.append(phase["phase"] + " " + check["check_id"].split(".")[-1])
    return issues, failures


def load_run(batch, folder, plan):
    summary = document(folder / "summary.json")
    manifest = document(folder / "manifest.json")
    problems = []
    if not summary:
        problems.append("missing or unreadable summary")
        # The runner flushes the run-level CSV just before writing the final JSON.
        raw = folder / "raw_results.csv"
        records = table(raw) if raw.is_file() else []
        if len(records) == 1:
            summary = records[0]
    row = {key: str(value).lower() if isinstance(value, bool) else value
           for key, value in summary.items()}
    if not summary:
        row["status"] = "incomplete"
    if not manifest:
        problems.append("missing or unreadable manifest")
    if ((summary and row.get("run_id") != folder.name) or
            (manifest and manifest.get("run_id") != folder.name)):
        problems.append("run ID mismatch")
    row["run_id"] = row.get("run_id") or folder.name
    for key in ("attempt_id", "block", "mission", "workflow_id", "workflow", "repo_setup",
                "compaction", "baseline_id", "same_setup_codex_id"):
        if summary and row.get(key) != plan[key]:
            problems.append(f"unexpected {key}")
        row.setdefault(key, plan[key])
    for key, filename in (("manifest_path", "manifest.json"), ("events_path", "events.jsonl")):
        path = folder / filename
        row[key] = path.relative_to(batch).as_posix() if path.is_file() else ""
    if row.get("status") not in TERMINAL:
        problems.append(manifest.get("failure_phase") or row.get("status") or "unknown outcome")
    elif manifest:
        if manifest.get("row") != plan or manifest.get("outcome") != row["status"]:
            problems.append("manifest assignment or outcome mismatch")
        if number(row.get("one_shot_pass")) != (row["status"] == "verified"):
            problems.append("inconsistent verdict")
        if number(row.get("owner_interventions")) != 0:
            problems.append("unaided attempt unconfirmed")
        if number(row.get("root_map_loaded")) != (plan["repo_setup"] == "guided"):
            problems.append("map exposure mismatch")
        trigger = 18500 if plan["compaction"] == "early_compaction" else None
        if manifest.get("trigger", "") != trigger:
            problems.append("trigger mismatch")
        if (any(key not in manifest for key in MATCH) or not isinstance(manifest.get("inputs"), dict)
                or not all(manifest["inputs"].get(k) for k in ("ticket", "delivery"))):
            problems.append("missing matching data")
    if row.get("protocol_deviation") or manifest.get("lost_usage_fields"):
        problems.append(row.get("protocol_deviation") or "incomplete_usage")
    issues, failures = diagnostics(folder)
    problems.extend(f"{issue} ×{count}" for issue, count in issues.items())
    if (folder / "workers.csv").is_file() and number(row.get("helper_peak_input_tokens")) is not None:
        for worker in table(folder / "workers.csv"):
            if (worker.get("role") != "lead" and worker.get("run_id") == folder.name and
                    number(worker.get("peak_input_tokens")) == number(row["helper_peak_input_tokens"])):
                row["helper_window_tokens"] = worker.get("window_tokens")
                break
    main = number(row.get("main_compactions"))
    team = number(row.get("team_compactions"))
    if main is not None and team is not None:
        row["helper_compactions"] = team - main
    row.update(plan=plan, manifest=manifest, problems=problems, failures=failures, deltas={})
    return row


def collect(batch, matrix):
    waves = [batch / name for name in ("wave1", "wave2") if (batch / name).is_dir()]
    rows = []
    empty = []
    for wave in waves or [batch]:
        for attempt, plan in matrix.items():
            assignment = wave / attempt
            if not assignment.is_dir():
                continue
            runs = [p for p in sorted(assignment.iterdir()) if p.is_dir() and any(
                (p / name).is_file() for name in ("launch.json", "summary.json", "manifest.json", "events.jsonl"))]
            if not runs:
                empty.append(assignment.relative_to(batch).as_posix())
            rows.extend(load_run(batch, p, plan) for p in runs)
    attempts = Counter(row["plan"]["attempt_id"] for row in rows)
    ids = Counter(row["run_id"] for row in rows)
    for row in rows:
        if attempts[row["plan"]["attempt_id"]] > 1 or ids[row["run_id"]] > 1:
            row["problems"].append("duplicate assignment or run ID")
    names = {w.name for w in waves or [batch]}
    missions = {row["plan"]["mission"] for row in rows}
    if "M4" in missions or "wave1" in names:
        missions.add("M4")
    if missions - {"M4"} or "wave2" in names:
        missions.update(("M1", "M2", "M3"))
    return rows, sorted(missions), empty


def comparisons(rows):
    valid = {row["attempt_id"]: row for row in rows if not row["problems"]}
    result = []
    conflicts = []
    for attempt, row in valid.items():
        controls = {"unguided": row["baseline_id"]}
        if row["repo_setup"] == "guided":
            controls["guided"] = row["same_setup_codex_id"]
        for label, control_id in controls.items():
            control = valid.get(control_id)
            if not control or attempt == control_id:
                continue
            a, b = row["manifest"], control["manifest"]
            mismatch = [key for key in MATCH if a[key] != b[key]]
            mismatch.extend(key for key in ("ticket", "delivery") if a["inputs"][key] != b["inputs"][key])
            if (row["mission"] != control["mission"] or row["compaction"] != control["compaction"]
                    or control["plan"]["method"] != "codex" or
                    control["repo_setup"] != ("guided" if label == "guided" else "original")):
                mismatch.append("control assignment")
            if mismatch:
                conflicts.append(f"{attempt} vs {control_id} differ in " + ", ".join(mismatch))
                continue
            delta = row["deltas"][label] = {}
            for metric in METRICS:
                value, base = number(row.get(metric)), number(control.get(metric))
                if value is None or base is None:
                    continue
                delta[metric] = value - base
                result.append(dict(zip(COMPARISON, (
                    row["run_id"], attempt, row["mission"], row["compaction"], label,
                    control_id, control["run_id"], metric, value, base, value - base))))
    return result, conflicts


def fmt(row, key, *, signed=False):
    value = row.get(key)
    if not isinstance(value, int) and number(value) is None:
        return NA
    if key.endswith("_ms"):
        return f"{int(value)/1000:+.1f}" if signed else f"{int(value)/1000:.1f}"
    return f"{int(value):+,}" if signed else f"{int(value):,}"


def peak(row, role):
    value = number(row.get(role + "_peak_input_tokens"))
    capacity = number(row.get(role + "_window_tokens"))
    if value is None:
        return NA
    return f"{value:,}/{capacity:,} ({value/capacity:.1%})" if capacity else f"{value:,}/{NA}"


def cells(*values):
    return "| " + " | ".join(str(v).replace("|", "\\|") for v in values) + " |"


def section(lines, rows, planned, matrix):
    rows.sort(key=lambda r: (r["plan"]["repo_setup"] == "guided", METHODS.index(r["plan"]["method"])))
    missing = sorted(set(planned) - {row["plan"]["attempt_id"] for row in rows})
    if missing:
        lines.extend(["No launch evidence for " + ", ".join(missing) + ".", ""])
    if not rows:
        return
    passed = sum(row.get("status") == "verified" for row in rows)
    flagged = sum(bool(row["problems"]) for row in rows)
    pairs = Counter(label for row in rows for label in row["deltas"])
    plain = sum(matrix[k]['baseline_id'] != k for k in planned)
    guided = sum(matrix[k]['repo_setup']=='guided' and matrix[k]['method']!='codex' for k in planned)
    lines.extend([f"The runner marked {passed}/{len(rows)} launches verified. "
                  f"{flagged} launches have evidence flags. "
                  f"{pairs['unguided']}/{plain} plain and {pairs['guided']}/{guided} guided comparisons available.", "",
                  cells("Assignment", "Repo", "Checks P/F/S", "Design/test", "Wall s",
                        "Δ vs plain", "Δ vs guided", "Outcome"),
                  "|---|---|---|---|---:|---:|---:|---|"])
    for row in rows:
        checks = "/".join(fmt(row, "checks_" + k) for k in ("passed", "failed", "skipped"))
        flags = "/".join({0: "no", 1: "yes"}.get(number(row.get(k)), NA)
                         for k in ("architecture_recorded", "regression_added"))
        deltas = []
        for label in ("unguided", "guided"):
            delta = row["deltas"].get(label)
            deltas.append(" / ".join(fmt(delta, k, signed=True) for k in
                          ("main_peak_input_tokens", "team_input_tokens", "wall_ms")) if delta else NA)
        lines.append(cells(row["plan"]["attempt_id"], row["plan"]["repo_setup"],
                           checks, flags, fmt(row, "wall_ms"), *deltas,
                           (row.get("status") or NA) + (" †" if row["problems"] else "")))
    lines.extend(["", cells("Assignment", "Main peak", "Helper peak", "Input", "Output",
                            "Compactions", "Handoffs", "Helpers"),
                  "|---|---:|---:|---:|---:|---:|---:|---:|"])
    for row in rows:
        tokens = [" + ".join(fmt(row, who + "_" + k + "_tokens") for who in ("main", "helper"))
                  + " = " + fmt(row, "team_" + k + "_tokens") for k in ("input", "output")]
        lines.append(cells(row["plan"]["attempt_id"], peak(row, "main"), peak(row, "helper"),
                           *tokens, fmt(row, "main_compactions") + " + " + fmt(row, "helper_compactions"),
                           fmt(row, "handoffs"),
                           fmt(row, "helpers_launched") + "/" + fmt(row, "max_parallel_helpers")))
    lines.append("")
    for row in rows:
        notes = list(row["problems"])
        if row["failures"]:
            notes.append("non-passing checks include " + ", ".join(row["failures"][:3]))
        if notes:
            lines.append(f"- {row['plan']['attempt_id']} ({row['run_id'][:8]}) · " + ", ".join(notes))
    lines.append("")


def report(rows, missions, matrix, empty, conflicts):
    groups = defaultdict(list)
    for row in rows:
        groups[row["plan"]["mission"], row["plan"]["compaction"]].append(row)
    count = len({r["plan"]["attempt_id"] for r in rows})
    planned_count = sum(p["mission"] in missions for p in matrix.values())
    lines = ["# Scored Django attempts", "",
             f"{len(rows)} launch records across {count} of {planned_count} retained assignments. "
             "Each cell has one planned attempt. These observations cannot establish a ranking.", "",
             "Every participant received the same explicit specification for their ticket. "
             "Plain means Codex without an added repository map. Guided means Codex with the map. "
             "Each Δ shows the attempt minus its matched control in **main peak tokens / team input tokens / wall seconds**.", "",
             "Wall time runs from ticket release through independent verification or failure. "
             "Concurrent launches can compete for resources. Compare time only at equal quality and treat "
             "it as observed under load. Caps count as failures. † marks records with incomplete or "
             "confounded evidence. Their measurements are provisional and excluded from pairs. "
             "A dash indicates an unavailable or inapplicable measurement.", "",
             "P/F/S counts final checks passed, failed and skipped. Design/test records a saved design and "
             "a regression flag. Automated checks leave design quality, test relevance, factual support and "
             "recovery after handoff open for blinded review.", "",
             "Peaks show the largest reported request divided by that worker’s reported capacity. "
             "Tokens show main + helpers = team, including replacement leads under main. "
             "Compactions count completed events as main + helpers. Helpers show launches / peak concurrent.", "",
             "The [raw results](raw_results.csv) use evidence paths relative to the input batch. "
             "The [matched differences](comparisons.csv) use milliseconds and numeric pass flags.", ""]
    if planned_count < 20 * len(missions):
        lines.extend(["At the owner's request Wave 2 was reduced from 60 to 15 after seven assignments had started. "
                      "Forty-five unlaunched assignments were removed. Four Windows checkout failures before ticket release "
                      "are preserved separately. The retained trials do not cover every combination.", ""])
    if empty or conflicts:
        lines.extend(["## Evidence gaps", ""])
        lines.extend("- No run record in " + path for path in empty)
        lines.extend("- " + message for message in conflicts)
        lines.append("")
    for mission in missions:
        for setting in ("default_compaction", "early_compaction"):
            planned = [k for k, p in matrix.items() if (p["mission"], p["compaction"]) == (mission, setting)]
            if planned:
                lines.extend([f"## {mission} · {setting.replace('_', ' ')}", ""])
                section(lines, groups[mission, setting], planned, matrix)
    return "\n".join(lines).rstrip() + "\n"


def main(batch, out, retained=None):
    if not batch.is_dir():
        raise SystemExit("Supply an existing batch directory.")
    matrix = {plan["attempt_id"]: plan for plan in table(ROOT / "matrix.csv")}
    with (ROOT / "data" / "raw_results.csv").open(encoding="utf-8-sig") as stream:
        fields = next(csv.reader(stream))
    rows, missions, empty = collect(batch, matrix)
    if retained is not None:
        if any(row["attempt_id"] not in retained for row in rows):
            raise ValueError("Unexpected launch outside the selected study")
        matrix = {k:v for k,v in matrix.items() if k in retained}
    if not missions:
        raise SystemExit("No scored wave or assignment records found.")
    pairs, conflicts = comparisons(rows)
    markdown = report(rows, missions, matrix, empty, conflicts)
    if out.exists() and any(out.iterdir()):
        raise SystemExit("Use a new or empty output directory to preserve existing evidence.")
    out.mkdir(parents=True, exist_ok=True)
    write_table(out / "raw_results.csv", fields, rows)
    write_table(out / "comparisons.csv", COMPARISON, pairs)
    (out / "report.md").write_text(markdown, encoding="utf-8")
    print(f"{len(rows)} launches, {sum(len(r['deltas']) for r in rows)} pairs. See {out / 'report.md'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    main(args.batch_dir, args.output_dir)
