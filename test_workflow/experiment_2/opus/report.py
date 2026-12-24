"""Collect automated outcomes from BASE/<slot_id>. The original archive stays read-only."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

if __package__:
    from . import decisions
else:
    import decisions


STATUS = {
    "verified": "pass", "did_not_pass": "fail", "no_submission": "fail",
    "infrastructure_failure": "infra", "wall_limit": "fail",
    "input_token_limit": "fail", "output_token_limit": "fail",
}
METRICS = {
    "lead_peak": "main_peak_input_tokens", "lead_capacity": "main_window_tokens",
    "helper_peak": "helper_peak_input_tokens", "lead_input": "main_input_tokens",
    "helper_input": "helper_input_tokens", "team_output": "team_output_tokens",
    "cached_input": "cached_input_tokens", "auto_compactions": "team_compactions",
    "main_compactions": "main_compactions", "lead_output": "main_output_tokens",
    "helper_output": "helper_output_tokens", "helpers_launched": "helpers_launched",
    "source_count": "source_calls", "repeat_lines": "repeat_lines",
    "lead_scout_overlap_lines": "lead_scout_overlap_lines", "handoffs": "handoffs",
    "restarts": "restarts", "requests_seen": "requests_seen", "worker_ms": "worker_ms",
    "first_patch_ms": "first_patch_ms", "submission_ms": "submission_ms",
    "verification_ms": "verification_ms",
}
SUITES = ("history1", "history2", "history3", "public", "private", "regressions")
CHECK_STATUSES = ("pass", "fail", "error", "skip", "expected_failure", "unexpected_success")


def _json(path, warnings):
    if path.is_file():
        try:
            data = json.loads(path.read_bytes())
            if isinstance(data, dict):
                return data
        except (UnicodeError, json.JSONDecodeError):
            pass
    warnings.append(f"Missing or incomplete {path.name}")
    return {}


def _table(path, warnings):
    rows = []
    if path.is_file():
        with path.open(encoding="utf-8-sig", newline="") as stream:
            try:
                reader = csv.DictReader(stream, strict=True)
                for row in reader:
                    if None in row or None in row.values():
                        break
                    rows.append(row)
                else:
                    if reader.fieldnames:
                        return rows
            except (csv.Error, UnicodeError):
                pass
    warnings.append(f"Missing or incomplete {path.name}")
    return rows


def _events(path, warnings):
    if path.is_file():
        with path.open("rb") as lines:
            for line in lines:
                try:
                    event = json.loads(line)
                except (UnicodeError, json.JSONDecodeError):
                    break
                if not isinstance(event, dict):
                    break
                yield event
            else:
                return
    warnings.append(f"Missing or incomplete {path.name}")


def _number(value):
    if value in ("", None):
        return None
    if isinstance(value, str) and value.isdecimal():
        value = int(value)
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid telemetry count {value!r}")
    return value


def _grade(record, evaluation, snapshots):
    """Keep separate denominators for saved revisions, final suites and the defective starter."""
    history = evaluation.get("history") or []
    if not isinstance(history, list) or len(history) > 3:
        raise ValueError("Expected up to three saved milestones")
    scores = {}
    for name in SUITES:
        early = name.startswith("history")
        stage = int(name[-1]) if early else 4
        item = (history[stage-1] if early and stage <= len(history) else evaluation.get(name))
        snapshot = snapshots.get(stage, {}) if name != "regressions" else {}
        summary = dict(suite=name, stage=stage, target="starter" if name == "regressions" else "submission",
                       revision=snapshot.get("revision"), checked=snapshot.get("checked"),
                       changed=snapshot.get("changed"))
        if isinstance(item, dict) and isinstance(item.get("checks"), list):
            rows = item["checks"]
            counts = Counter(c["status"] for c in rows)
            if set(counts).difference(CHECK_STATUSES) or len({c["id"] for c in rows}) != len(rows):
                raise ValueError(f"Invalid checks for {record['slot_id']} {name}")
            for c in rows:
                record["checks"].append(dict(summary, id=c["id"], status=c["status"]))
            summary.update(total=len(rows), passed=item.get("passed"), complete=item.get("complete"),
                           duration_ms=item.get("duration_ms"), process_error=item.get("process_error"))
            summary.update({k: counts[k] for k in CHECK_STATUSES})
            if name != "regressions" and (item.get("passed") is not True or not rows
                    or counts["pass"] != len(rows) or item.get("complete") is False or item.get("process_error")):
                scores[name] = False
            else:
                scores[name] = True
        record["check_counts"].append(summary)
        record[name + "_count"] = summary.get("total")
        record[name + "_passes"] = summary.get("pass")
    # Earlier snapshots measure progress. The runner grades delivery on the final revision.
    record["regression_detects"] = evaluation.get("detects", record.get("regression_detects"))
    if record["status"] == "pass" and (not scores.get("public") or not scores.get("private")
            or record["regression_detects"] is False or record.get("one_shot_pass") is False
            or record.get("requests_seen") not in (None, 4)):
        record.update(status="pending", reason="Verified status lacks matching evaluation evidence")
    if record["public_count"] is not None and record["private_count"] is not None:
        record["checks_passed"] = record["public_passes"] + record["private_passes"]
        record["checks_failed"] = record["public_count"] + record["private_count"] - record["checks_passed"]
    # A regression check is expected to fail on the starter. Failure reasons need human review.
    record["starter_assertions"] = record["check_counts"][-1].get("fail")


def _attempt(folder, plan):
    warnings = []
    m = _json(folder / "manifest.json", warnings)
    row = m.get("row", {})
    slot = plan["slot_id"]
    if not m.get("runId") or not m.get("block_id"):
        raise ValueError(f"Cannot attribute launch without manifest and run/block IDs in {folder}")
    for key in ("slot_id", "mission", "arm"):
        if plan[key] != row.get(key):
            raise ValueError(f"{slot} does not match manifest {key}")
    for key, value in plan.items():
        if str(row.get(key, value)).casefold() != value.casefold():
            raise ValueError(f"{slot} does not match manifest {key}")
    if m.get("effort", plan["effort"]) != plan["effort"]:
        raise ValueError(f"{slot} does not match requested effort")
    result = _json(folder / "result.json", warnings)
    run = m["runId"]
    raw = _table(folder / "raw_results.csv", warnings)
    if len(raw) > 1:
        raise ValueError(f"Ambiguous raw_results.csv in {folder}")
    metrics = (raw[0] if raw else {}) | result
    status = STATUS.get(result.get("status"), "pending")
    record = dict(plan, run_id=run, block_id=m["block_id"], model=m.get("model"), cli=m.get("cli"),
                  started=m.get("started"), started_at_utc=metrics.get("started_at_utc"),
                  ended_at_utc=metrics.get("ended_at_utc"), raw_path=str(folder),
                  runner_status=result.get("status"), status=status, checks=[], check_counts=[],
                  evidence="manual review outstanding", warnings=warnings)
    if status != "pass":
        record["reason"] = result.get("status") or "No terminal result"
    for key in ("root_map_loaded", "protocol_deviation", "patch_hash", "regression_added",
                "regression_detects", "review_required", "one_shot_pass", "submitted",
                "failure", "check_failure", "owner_interventions"):
        record[key] = metrics.get(key) if metrics.get(key) != "" else None
    for key, source in METRICS.items():
        record[key] = _number(metrics.get(source))
    parallel = _number(metrics.get("max_parallel_helpers"))
    wall = _number(metrics.get("wall_ms"))
    record["elapsed_s"] = wall / 1000 if wall is not None else None

    def verify(item):
        if item.get("run_id") not in ("", None, run):
            raise ValueError(f"Mixed runs in {folder}")

    for item in [result, *raw]:
        verify(item)
    for name in ("workers", "usage_events", "source_calls"):
        record[name] = _table(folder / (name + ".csv"), warnings)
        for item in record[name]:
            verify(item)
    # Each worker represents one transport invocation. Model requests are usage rows.
    record["invocations"] = len(record["workers"]) or None
    record["peak_workers"] = (parallel + 1 if parallel is not None and
                              (record["workers"] or record["helpers_launched"] is not None) else None)
    snapshots = {}
    complete = False
    event_counts = Counter()
    for event in _events(folder / "events.jsonl", warnings):
        verify(event)
        kind = event.get("type")
        event_counts[kind] += 1
        if kind in ("milestone", "submission"):
            snapshots[event.get("ordinal")] = event
        complete = kind == "run_end"
    if not complete:
        warnings.append("No terminal event")
    if complete:
        record["model_requests"] = event_counts["usage"]
        record["visible_checks"] = event_counts["check_end"]
        if record["restarts"] is None:
            record["restarts"] = event_counts["restart"]
        if record["requests_seen"] is None:
            record["requests_seen"] = event_counts["release"] or None
    evaluation = {}
    if (folder / "evaluation.json").exists() or result.get("status") in ("verified", "did_not_pass"):
        evaluation = _json(folder / "evaluation.json", warnings)
    _grade(record, evaluation, snapshots)
    return decisions._measures(record)


def collect(base: Path) -> list[dict]:
    """Read a single study block. Never infer an attempt from an empty planning slot."""
    base = Path(base).resolve(strict=True)
    if not base.is_dir():
        raise NotADirectoryError(base)
    slots = {s["slot_id"]: s for s in decisions.schedule()}
    for path in base.glob("*/manifest.json"):
        if path.parent.name not in slots:
            raise ValueError(f"Unscheduled launch folder {path.parent}")
    rows = []
    for slot, plan in slots.items():
        folder = base / slot
        if folder.is_dir() and any(folder.iterdir()):
            rows.append(_attempt(folder, plan))
    if rows and all(isinstance(r["started"], str) and r["started"] for r in rows):
        rows.sort(key=lambda r: r["started"])
    for field in ("model", "cli"):
        if len({r[field] for r in rows if r[field]}) > 1:
            raise ValueError(f"Different {field} versions in one block")
    decisions.analyze(rows)
    return rows


def export(base, output):
    records = collect(base)
    output = Path(output)
    summary = decisions.export(records, output)
    with (output / "check_counts.csv").open("x", encoding="utf-8", newline="") as stream:
        fields = ("slot_id", "run_id", "suite", "stage", "target", "revision", "checked", "changed",
                  "total", *CHECK_STATUSES, "passed", "complete", "process_error", "duration_ms")
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        for r in records:
            for item in r["check_counts"]:
                writer.writerow(dict(item, slot_id=r["slot_id"], run_id=r["run_id"]))
    with (output / "report.md").open("a", encoding="utf-8") as stream:
        stream.write("\n## Automated checks by attempt\n\n")
        stream.write("Manual evidence and regression review remain open. Delivery uses the final revision. "
                     "Counts show passes / checks. "
                     "Starter failures count assertion failures only. Missing suites are unknown. "
                     "See check_counts.csv for stage totals and raw_results.csv for archive warnings.\n\n")
        stream.write("| Slot | Runner | Outcome | Requests | Public | Private | Starter failures | Warnings |\n"
                     "| --- | --- | --- | --- | --- | --- | --- | --- |\n")
        for r in records:
            counts = [f"{r[k+'_passes']} / {r[k+'_count']}" if r[k+"_count"] is not None else "unknown"
                      for k in ("public", "private")]
            values = (r["slot_id"], r["runner_status"], r["status"], r["requests_seen"], *counts,
                      r["starter_assertions"], len(r["warnings"]))
            stream.write("| " + " | ".join("unknown" if v is None else str(v) for v in values) + " |\n")
        stream.write("\n## Work by attempt\n\n")
        stream.write("| Slot | Lead peak | Window used | Lead input | Helper input | Team input | "
                     "Team output | Seconds | Worker invocations | Peak workers |\n"
                     "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
        for r in records:
            fraction = r["lead_fraction"]
            values = (r["slot_id"], r["lead_peak"], f"{fraction:.2%}" if fraction is not None else None,
                      r["lead_input"], r["helper_input"], r["team_input"], r["team_output"],
                      r["elapsed_s"], r["invocations"], r["peak_workers"])
            stream.write("| " + " | ".join("unknown" if v is None else str(v) for v in values) + " |\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(export(args.base, args.output)["stage"], "· automated report only")
