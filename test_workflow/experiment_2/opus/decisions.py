"""Summarize the exploratory six-mission Study 1. Never dispatch work."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import mean


DESIGN = Path(__file__).resolve().parents[2] / "study_design"
# Digest normalized LF text so a Windows checkout keeps the same allocation.
SCHEDULE = {
    "pilots.csv": "b6522a91d9d362cd1041fced36fe650bd9b326ab42a3a3ac8ced4abe4e368abd",
    "layout.csv": "56c281c18f92d7bca637e48b5b5404b75e4464c011de95dcf032b05c1b2e0151",
}
VALID = ("pass", "fail")
STAGES = ("pilot", "round1", "round2")
COUNTERS = ("lead_peak", "lead_capacity", "helper_peak", "lead_input", "helper_input",
            "cached_input", "team_output", "auto_compactions", "restarts", "handoffs",
            "invocations", "peak_workers")
MEASURES = (*COUNTERS, "team_input", "team_tokens", "lead_fraction", "elapsed_s")
DETAILS = ("workers", "usage_events", "source_calls", "checks", "facts")
RAW_COLUMNS = ("slot_id", "run_id", "block_id", "status", "retry_of", "blind_review",
               "authorized", "reason", "raw_path", "evidence", *MEASURES)


def schedule():
    rows = []
    for name, digest in SCHEDULE.items():
        text = (DESIGN / name).read_text(encoding="utf-8")
        if hashlib.sha256(text.encode()).hexdigest() != digest:
            raise ValueError(f"Changed schedule: {name}")
        rows.extend(csv.DictReader(io.StringIO(text)))
    return rows


def _known(values, operation=sum):
    """Missing observations cannot contribute a zero to a total or a mean."""
    values = list(values)
    return operation(values) if values and None not in values else None


def _measures(record):
    for key in COUNTERS:
        value = record.get(key)
        minimum = 1 if key == "lead_capacity" else 0
        if value is not None and (type(value) is not int or value < minimum):
            raise ValueError(f"Invalid {key} in {record['run_id']}")
    seconds = record.get("elapsed_s")
    if seconds is not None and (type(seconds) not in (int, float)
                                or not math.isfinite(seconds) or seconds < 0):
        raise ValueError("Invalid elapsed_s")
    inputs = _known([record.get("lead_input"), record.get("helper_input")])
    tokens = _known([inputs, record.get("team_output")])
    for key, expected in (("team_input", inputs), ("team_tokens", tokens)):
        if record.get(key) is not None and record[key] != expected:
            raise ValueError(f"Inconsistent {key}")
    for part, total in (("cached_input", inputs), ("lead_peak", record.get("lead_input")),
                        ("helper_peak", record.get("helper_input"))):
        if total is not None and record.get(part) is not None and record[part] > total:
            raise ValueError(f"{part} exceeds total input")
    peak, capacity = record.get("lead_peak"), record.get("lead_capacity")
    return dict(record, team_input=inputs, team_tokens=tokens,
                lead_fraction=peak / capacity if None not in (peak, capacity) else None)


def _index(records, slots):
    """A chain has one first launch, then only approved replacements of invalid runs."""
    history = {key: [] for key in slots}
    seen, issues = set(), []
    block, last_round = None, 0
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Expected a JSON object per launch")
        for key in ("run_id", "slot_id", "block_id"):
            if not isinstance(record.get(key), str) or not record[key].strip():
                raise ValueError(f"Missing {key}")
        slot, run = record["slot_id"], record["run_id"]
        if slot not in slots or run in seen:
            raise ValueError(f"Unknown slot or duplicate launch: {slot}, {run}")
        seen.add(run)
        block = block or record["block_id"]
        if record["block_id"] != block:
            raise ValueError("Analyze each frozen block separately")
        for key, expected in slots[slot].items():
            if key in record and str(record[key]) != expected:
                raise ValueError(f"{slot} does not match scheduled {key}")
        if record.get("status") not in (*VALID, "infra", "pending"):
            raise ValueError(f"Unknown status in {run}")
        chain = history[slot]
        if chain:
            prior = chain[-1]
            if (prior["status"] != "infra" or prior.get("blind_review") is not True
                    or record.get("retry_of") != prior["run_id"]
                    or record.get("authorized") is not True):
                raise ValueError(f"Invalid replacement of {prior['run_id']}")
        elif record.get("retry_of") is not None:
            raise ValueError(f"Missing original launch for {run}")
        for table in DETAILS:
            if record.get(table) is not None and (not isinstance(record[table], list)
                                                  or not all(isinstance(r, dict) for r in record[table])):
                raise ValueError(f"Expected a list of records for {table}")
        current = int(slots[slot]["repeat"])
        if current < last_round:
            issues.append(f"{run} recorded after a later round")
        last_round = max(last_round, current)
        chain.append(_measures(record))
    return block, history, issues


def _summary(keys, history, valid):
    first = [history[key][0] for key in keys if history[key]]
    rows = [valid[key] for key in keys if key in valid]
    passes = sum(r["status"] == "pass" for r in rows)
    result = dict(assigned=len(keys), first_launches=len(first),
                  first_passes=sum(r["status"] == "pass" for r in first),
                  infra=sum(r["status"] == "infra" for key in keys for r in history[key]),
                  not_started=len(keys) - len(first), valid=len(rows), passes=passes,
                  failures=len(rows) - passes, unresolved=len(keys) - len(rows),
                  passes_min=passes, passes_max=passes + len(keys) - len(rows))
    for name in MEASURES:
        values = [r.get(name) for r in rows]
        result[name + "_n"] = sum(v is not None for v in values)
        result[name + "_mean"] = _known(values, mean)
        if name not in ("lead_peak", "helper_peak", "lead_capacity", "lead_fraction", "peak_workers"):
            result[name] = _known(values)
    for name in ("team_input", "team_output", "team_tokens"):
        result[name + "_per_pass"] = result[name] / passes if passes and result[name] is not None else None
    for status, name in (("pass", "verified"), ("fail", "terminated")):
        result[name + "_seconds_mean"] = _known(
            (r.get("elapsed_s") for r in rows if r["status"] == status), mean)
    facts = [fact for r in rows for fact in r.get("facts") or []]
    result["runs_with_facts"] = sum(bool(r.get("facts")) for r in rows)
    for key in ("supported", "applied", "reviewers_agree", "probable_unblinding"):
        result[key + "_n"] = sum(type(f.get(key)) is bool for f in facts)
        result[key] = sum(f.get(key) is True for f in facts) if result[key + "_n"] else None
    return result


def _gate(groups, history, valid, issues):
    stats = {}
    stage = "complete"
    for name, keys in groups.items():
        result = _summary(keys, history, valid)
        plain = [k for k in keys if k.endswith("-A")]
        result["plain_passes"] = sum(valid[k]["status"] == "pass" for k in plain if k in valid)
        stats[name] = result
        if stage != "complete":
            if result["first_launches"]:
                issues.append(f"{name} entered before clearing {stage}")
        elif result["unresolved"]:
            stage = name
        elif name == "pilot" and result["passes"] not in (1, 2):
            stage = "pilot_stop"
        elif name == "round1" and (result["plain_passes"] == 6 or result["passes"] <= 1):
            stage = "round1_stop"
    for slot, chain in history.items():
        if chain and slot not in valid:
            issues.append(f"{slot} awaits review ({chain[-1]['status']})")
    if issues:
        stage = "review"
    remaining = [k for k in groups.get(stage, []) if not history[k]]
    return dict(stage=stage, remaining=remaining, issues=issues, **stats)


def _pair(slot, valid):
    other, plain = valid.get(slot["slot_id"]), valid.get(slot["baseline"])
    both = other is not None and plain is not None
    row = dict(arm=slot["arm"], mission=slot["mission"], repeat=slot["repeat"],
               slot_id=slot["slot_id"], baseline=slot["baseline"], valid=both,
               joint_pass=other["status"] == plain["status"] == "pass" if both else None,
               pass_delta=(other["status"] == "pass") - (plain["status"] == "pass") if both else None)
    for name in MEASURES:
        row[name + "_delta"] = (other[name] - plain[name] if both and other.get(name) is not None
                                and plain.get(name) is not None else None)
    return row


def _outcome(delta):
    return "win" if delta > 0 else "loss" if delta < 0 else "tie"


def _mission(arm, mission, pairs, valid):
    """Compute two-attempt missions, including attainable extremes for missing deliveries."""
    row = dict(arm=arm, mission=mission)
    for label, key in (("plain", "baseline"), ("alternative", "slot_id")):
        runs = [valid.get(p[key]) for p in pairs]
        row[label + "_passes"] = sum(r is not None and r["status"] == "pass" for r in runs)
        row[label + "_missing"] = runs.count(None)
        row[label + "_peak_mean"] = _known((r.get("lead_peak") if r else None for r in runs), mean)
    delta = row["alternative_passes"] - row["plain_passes"]
    a, b = row["plain_missing"], row["alternative_missing"]
    peaks = row["alternative_peak_mean"], row["plain_peak_mean"]
    row.update(outcome=None if a or b else _outcome(delta),
               all_fail=_outcome(delta), all_pass=_outcome(delta + b - a),
               worst=_outcome(delta - a), best=_outcome(delta + b),
               lower_peak=peaks[0] < peaks[1] if None not in peaks else None)
    return row


def _contrast(arm, pairs, missions):
    joint = [p for p in pairs if p["joint_pass"]]
    row = dict(arm=arm, baseline="A", valid_pairs=sum(p["valid"] for p in pairs),
               joint_passes=len(joint), peak_pairs=sum(m["lower_peak"] is not None for m in missions),
               lower_peaks=sum(m["lower_peak"] is True for m in missions))
    for key in ("outcome", "all_fail", "all_pass", "worst", "best"):
        prefix = "" if key == "outcome" else key + "_"
        for label, count in (("win", "wins"), ("loss", "losses"), ("tie", "ties")):
            row[prefix + count] = sum(m[key] == label for m in missions)
    for name in ("lead_peak", "team_input", "team_output", "team_tokens", "elapsed_s"):
        row["joint_" + name + "_delta_mean"] = _known((p[name + "_delta"] for p in joint), mean)
    return row


def _compute(records):
    slots = {s["slot_id"]: s for s in schedule()}
    block, history, issues = _index(records, slots)
    valid = {key: rows[-1] for key, rows in history.items() if rows and rows[-1]["status"] in VALID}
    groups = {name: [k for k, s in slots.items() if int(s["repeat"]) == i]
              for i, name in enumerate(STAGES)}
    report = _gate(groups, history, valid, issues)
    scored = groups["round1"] + groups["round2"]
    arms = {a: _summary([k for k in scored if slots[k]["arm"] == a], history, valid) for a in "ABC"}
    logs = [valid[k]["auto_compactions"] for k in scored if slots[k]["arm"] == "A"
            and k in valid and valid[k].get("auto_compactions") is not None]
    compaction = dict(observed=len(logs), automatic_attempts=sum(n > 0 for n in logs))
    pairs, missions, comparisons = [], [], {}
    for arm in "BC":
        paired = [_pair(slots[k], valid) for k in scored if slots[k]["arm"] == arm]
        outcomes = [_mission(arm, m, [p for p in paired if p["mission"] == m], valid)
                    for m in sorted({p["mission"] for p in paired})]
        comparisons[arm] = _contrast(arm, paired, outcomes)
        pairs.extend(paired)
        missions.extend(outcomes)
    report.update(block_id=block, exploratory=True, arms=arms, comparisons=comparisons,
                  compaction=compaction)
    ledger = []
    for key, chain in history.items():
        ledger.append(dict(slots[key], launches=len(chain), first_run=chain[0]["run_id"] if chain else None,
                           first_status=chain[0]["status"] if chain else None,
                           status=chain[-1]["status"] if chain else "not_started",
                           valid_run=valid.get(key, {}).get("run_id")))
    return report, ledger, pairs, missions


def analyze(records):
    """Return a descriptive report and eligible unstarted slots. This grants no permissions."""
    return _compute(records)[0]


def _display(value):
    if value is None:
        return "unknown"
    if type(value) is bool:
        return "yes" if value else "no"
    return f"{value:,.2f}" if isinstance(value, float) else str(value)


def _markdown(report):
    p, r, s = (report[k] for k in STAGES)
    explanations = {
        "pilot": "Await all three unscored pilots.",
        "pilot_stop": "Stop. Revisit difficulty and use new pilots.",
        "round1": "Pilot criterion met. First scored round incomplete.",
        "round1_stop": "Stop after round one. These results are descriptive only.",
        "round2": "First round cleared. Repeats incomplete.",
        "complete": "Both scored rounds complete. Each comparison has six paired missions.",
        "review": "Hold for review. See decision.json for affected records.",
    }
    lines = [
        "# Study 1 · Exploratory analysis",
        "",
        explanations[report["stage"]] + " No launch is authorized by this report.",
        "",
        "Results are descriptive only. This study has no adoption threshold or stress-study trigger.",
        "",
        "| Stage | Valid outcomes / slots | Plain passes | Total passes |",
        "| --- | --- | --- | --- |",
        f"| Pilot | {p['valid']} / 3 | {p['plain_passes']} | {p['passes']} |",
        f"| Round one | {r['valid']} / 18 | {r['plain_passes']} | {r['passes']} |",
        f"| Round two | {s['valid']} / 18 | {s['plain_passes']} | {s['passes']} |",
        "",
        "Only one or two pilot passes meet the difficulty criterion. Once round one has "
        "18 valid outcomes, stop at six plain passes or at most one total pass.",
        "",
        "## Scored delivery",
        "",
        "A is plain Codex. B adds the application map. C uses V1 without a map. "
        "All use medium effort and default compaction. Pilots are excluded.",
        "",
        "| Arm | First passes / launches | Passes / valid | Failed | Infra events | Never started | Pass bounds / 12 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for arm, a in report["arms"].items():
        lines.append(f"| {arm} | {a['first_passes']} / {a['first_launches']} | {a['passes']} / {a['valid']} "
                     f"| {a['failures']} | {a['infra']} | {a['not_started']} | {a['passes_min']}–{a['passes_max']} |")
    lines += [
        "",
        "Bounds fill every unresolved slot with failure, then success. These are hypothetical extremes. "
        "First launches include invalid infrastructure attempts. Valid outcomes use approved replacements.",
        "",
        "## Mission comparisons",
        "",
        "| Contrast | Valid attempt pairs / 12 | Wins | Losses | Ties | Wins range | Losses range | "
        "Lower mean peak / observed missions |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for arm, c in report["comparisons"].items():
        lines.append(f"| {arm} vs A | {c['valid_pairs']} | {c['wins']} | {c['losses']} | {c['ties']} "
                     f"| {c['worst_wins']}–{c['best_wins']} | {c['best_losses']}–{c['worst_losses']} "
                     f"| {c['lower_peaks']} / {c['peak_pairs']} |")
    lines += [
        "",
        "Each completed mission compares pass counts over two attempts per arm. "
        "Lower mean peak compares each arm's two lead token peaks with the plain mean. "
        "Ranges assign missing outcomes against and then in favor of the alternative. "
        "Incomplete comparisons are inconclusive. Ties do not demonstrate equivalence.",
        "",
        "## Work and verification",
        "",
        "| Arm | Mean lead peak | Lead input | Helper input | Team input | Cached | Output | "
        "Team tokens / pass | Mean verified s | Mean failed s |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for arm, a in report["arms"].items():
        fields = ("lead_peak_mean", "lead_input", "helper_input", "team_input", "cached_input",
                  "team_output", "team_tokens_per_pass", "verified_seconds_mean", "terminated_seconds_mean")
        lines.append(f"| {arm} | " + " | ".join(_display(a[k]) for k in fields) + " |")
    lines += [
        "",
        "Work includes valid failures and repeated history. Cached input is already included. "
        "Time has zero decision weight. Jointly successful pairs form a selected subset in comparisons.csv.",
        "",
        "## Fact review",
        "",
        "| Arm | Valid runs with reviewed facts | Supported / observed | Applied / observed | "
        "Reviewer agreement / observed | Probable unblinding / observed |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for arm, a in report["arms"].items():
        counts = [f"{a[k]} / {a[k + '_n']}" if a[k + "_n"] else "unknown"
                  for k in ("supported", "applied", "reviewers_agree", "probable_unblinding")]
        lines.append(f"| {arm} | {a['runs_with_facts']} | " + " | ".join(counts) + " |")
    compaction = report["compaction"]
    observed = compaction["observed"]
    compacted = (f"{compaction['automatic_attempts']} of {observed} observed scored A attempts "
                 "compacted automatically. Attempts without telemetry are excluded."
                 if observed else "Unknown. No scored A attempt has compaction telemetry.")
    lines += [
        "",
        "## Natural compaction",
        "",
        compacted,
        "",
    ]
    return "\n".join(lines)


def _write_csv(path, rows, initial=()):
    fields = dict.fromkeys([*initial, *(k for r in rows for k in r)])
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                             for k, v in row.items()})


def export(records, output_dir):
    """Write a new offline report directory, retaining the input records and unknown values."""
    records = list(records)
    report, ledger, pairs, missions = _compute(records)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=False)
    with (out / "records.jsonl").open("x", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
    (out / "decision.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (out / "report.md").write_text(_markdown(report), encoding="utf-8")
    _write_csv(out / "allocation.csv", ledger)
    _write_csv(out / "raw_results.csv", [_measures({k: v for k, v in r.items() if k not in DETAILS})
                                         for r in records], RAW_COLUMNS)
    for table in DETAILS:
        details = [dict(d, slot_id=r["slot_id"], run_id=r["run_id"])
                   for r in records for d in r.get(table) or []]
        _write_csv(out / (table + ".csv"), details, ("slot_id", "run_id"))
    summaries = [dict(group=name, **report[name]) for name in STAGES]
    summaries.extend(dict(group=arm, **a) for arm, a in report["arms"].items())
    _write_csv(out / "summary.csv", summaries)
    _write_csv(out / "pairs.csv", pairs)
    _write_csv(out / "missions.csv", missions)
    _write_csv(out / "comparisons.csv", list(report["comparisons"].values()))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, help="Adjudicated JSON Lines file in launch order")
    parser.add_argument("output", type=Path, help="New directory for the analysis")
    args = parser.parse_args()
    with args.records.open(encoding="utf-8-sig") as source:
        result = export((json.loads(line) for line in source if line.strip()), args.output)
    print(result["stage"], "· offline report only")
