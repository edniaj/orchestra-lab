"""Publish the seven-setup study from collector records. Never run a participant or grader."""
import csv
import json
from pathlib import Path
from statistics import mean


ARMS = {"A": "Plain Codex", "B": "Codex + map", "C": "V1", "D": "V1.5",
        "R": "Ryan", "P": "pstack", "X": "Dex"}
MISSIONS = {"F04": "Cycle count", "F05": "Campaign", "F06": "Forecast"}
VALID = ("pass", "fail")
TOTALS = ("lead_input", "helper_input", "team_input", "cached_input", "uncached_input",
          "lead_output", "helper_output", "team_output", "team_tokens", "helpers_launched",
          "notes_saved", "handoffs", "restarts", "auto_compactions", "main_compactions",
          "invocations", "model_requests", "public_passes", "public_count", "private_passes",
          "private_count", "faults_detected", "faults_total")
METRICS = (*TOTALS, "lead_peak", "lead_capacity", "lead_fraction", "helper_peak", "peak_workers",
           "elapsed_s", "submission_s", "verification_s")


def _known(rows, key, operation=sum):
    values = [row.get(key) for row in rows]
    return operation(values) if values and None not in values else None


def _calls(record):
    """Preserve event order across lead sessions, ignoring helpers and non-usage markers."""
    leads = {w["worker_id"]: w["role"] for w in record.get("workers") or []
             if w["role"] in ("lead", "lead-research")}
    events = [e for e in record.get("usage_events") or []
              if e["worker_id"] in leads and e["event_type"] == "usage"]
    calls = []
    for e in sorted(events, key=lambda event: int(event["event_no"])):
        call = dict(worker=e["worker_id"], role=leads[e["worker_id"]], stage=e["stage"])
        for key in ("input_tokens", "window_tokens", "cached_input_tokens", "output_tokens", "elapsed_ms"):
            call[key] = int(e[key]) if e.get(key) not in ("", None) else None
        calls.append(call)
    return calls


def _slots(rows):
    slots = {f"{mission}-1-{arm}": dict(slot_id=f"{mission}-1-{arm}", mission=mission,
             arm=arm, status="unstarted", calls=[]) for mission in MISSIONS for arm in ARMS}
    for key in ("block_id", "model", "cli"):
        if len({r[key] for r in rows if r.get(key)}) > 1:
            raise ValueError(f"Mixed {key} in one report")
    for record in rows:
        sid = record["slot_id"]
        slot = slots.get(sid)
        if not slot or slot["status"] != "unstarted" or record["status"] not in (*VALID, "pending", "infra"):
            raise ValueError(f"Unexpected or duplicate result for {sid}")
        if (record["mission"] != slot["mission"] or record["arm"] != slot["arm"]
                or record.get("effort", "medium") != "medium" or record.get("compaction", "default") != "default"):
            raise ValueError(f"Mismatched assignment for {sid}")
        slot.update({k: record.get(k) for k in (*METRICS, "status", "assessment", "reason", "warnings",
                                               "starter_hits", "portable_hits", "test_ids", "evidence")})
        slot["calls"] = _calls(record)
        if None not in (slot["team_input"], slot["cached_input"]):
            slot["uncached_input"] = slot["team_input"] - slot["cached_input"]
        for key in ("submission", "verification"):
            ms = record.get(key + "_ms")
            if ms is not None:
                slot[key + "_s"] = ms / 1000
    return slots


def _summary(arm, group):
    valid = [r for r in group if r["status"] in VALID]
    passed = [r for r in valid if r["status"] == "pass"]
    failed = [r for r in valid if r["status"] == "fail"]
    counts = {k: sum(r["status"] == k for r in group) for k in ("unstarted", "pending", "infra")}
    unresolved = len(group) - len(valid)
    result = dict(arm=arm, workflow=ARMS[arm], planned=len(group), started=len(group)-counts["unstarted"],
                  **counts, valid=len(valid), failures=len(failed), unresolved=unresolved,
                  passes_min=len(passed), passes_max=len(passed)+unresolved)
    for key in METRICS:
        result[key+"_n"] = sum(r[key] is not None for r in valid)
        if key in TOTALS:
            result[key] = _known(valid, key)
        else:
            result[key+"_mean"] = _known(valid, key, mean)
            result[key+"_max"] = _known(valid, key, max)
    tokens = result["team_tokens"]
    result.update(verified_seconds_mean=_known(passed, "elapsed_s", mean),
                  termination_seconds_mean=_known(failed, "elapsed_s", mean),
                  tokens_per_pass=tokens / len(passed) if passed and tokens is not None else None,
                  passes=len(passed))
    return result


def _pair(item, ref):
    valid = item["status"] in VALID and ref["status"] in VALID
    delta = (item["status"] == "pass") - (ref["status"] == "pass")
    a, b = item["status"] not in VALID, ref["status"] not in VALID
    pair = dict(mission=item["mission"], arm=item["arm"], baseline=ref["arm"],
                slot_id=item["slot_id"], reference_id=ref["slot_id"], status=item["status"],
                reference_status=ref["status"], valid=valid, joint_pass=item["status"] == ref["status"] == "pass"
                if valid else None)
    for key in METRICS:
        pair[key+"_delta"] = item[key]-ref[key] if valid and None not in (item[key], ref[key]) else None
    # Missing outcomes are imputed only in the sensitivity columns.
    pair.update(all_fail=delta, all_pass=delta+a-b, worst=delta-b, best=delta+a,
                pass_delta=delta if valid else None)
    return pair


def _contrasts(slots):
    pairs, contrasts = [], []
    for baseline in ("A", "C"):
        for arm in ("BCDRPX" if baseline == "A" else "BDRPX"):
            group = [_pair(slots[f"{m}-1-{arm}"], slots[f"{m}-1-{baseline}"]) for m in MISSIONS]
            pairs.extend(group)
            matched = [p for p in group if p["valid"]]
            joint = [p for p in matched if p["joint_pass"]]
            summary = dict(arm=arm, baseline=baseline, valid=len(matched), joint=len(joint))
            for key in ("lead_peak", "lead_fraction", "team_input", "team_output", "elapsed_s", "faults_detected"):
                for prefix, subset in (("", matched), ("joint_", joint)):
                    summary[prefix+key] = _known(subset, key+"_delta", mean)
            for key in ("worst", "best", "all_pass", "all_fail", "pass_delta"):
                summary[key] = _known(group, key)
            contrasts.append(summary)
    return pairs, contrasts


def _number(value, spec=",", suffix=""):
    return format(value, spec)+suffix if value is not None else "—"


def _ratio(row, part, total):
    a, b = row.get(part), row.get(total)
    return f"{a}/{b}" if None not in (a, b) and b else "—"


def _report(slots, stats, contrasts):
    valid = sum(s["valid"] for s in stats)
    started = sum(s["started"] for s in stats)
    passes = sum(s["passes"] for s in stats)
    lines = [
        "# Seven setups on Tryton and Django", "",
        f"**{passes} verified first attempts from {started} starts.** {valid} of {len(slots)} planned slots have valid outcomes. "
        "Each setup had one slot per mission, medium reasoning and default automatic compaction. "
        "Only Codex + map received the application map. Comparing it with V1 changes both workflow and navigation. "
        "Time has zero weight. These three missions support descriptive comparisons only.", "",
        "[Interactive comparison](index.html) · [Setup totals](arm_summary.csv) · [Mission pairs](paired.csv) · "
        "[Launches](raw_results.csv) · [Calls](usage_events.csv)", "",
        "## First attempts", "",
        "| Workflow | Starts | Valid | Mean lead peak | Team input | Uncached | Output | Helpers | Notes | "
        "Mean verified time | Private | Defects caught | Passes / starts |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in stats:
        fields = (s["workflow"], str(s["started"]), str(s["valid"]), _number(s["lead_fraction_mean"], ".2%"),
                  *(_number(s[k]) for k in ("team_input", "uncached_input", "team_output", "helpers_launched", "notes_saved")),
                  _number(s["verified_seconds_mean"], ",.0f", " s"), _ratio(s, "private_passes", "private_count"),
                  _ratio(s, "faults_detected", "faults_total"), _ratio(s, "passes", "started"))
        lines.append("| " + " | ".join(fields) + " |")
    lines += ["", "Work totals cover valid outcomes including failures. Team input sums lead and helper calls, "
              "counting repeated history and cached input once per call. The lead peak is the largest single "
              "lead input divided by that call’s reported capacity, averaged across missions. Dex includes both "
              "lead sessions when present. Verified time includes grading. Dashes indicate unavailable values.", "",
              "## Same-mission differences", "",
              "Subtract the reference from the workflow. Work differences are means over valid pairs. "
              "Delivery differences count passes across three missions. Brackets give worst and best possible "
              "differences with unresolved outcomes. Every incomplete comparison is inconclusive.", "",
              "| Workflow | Reference | Valid pairs | Both passed | Lead peak Δ (tokens) | Team input Δ | "
              "Output Δ | Defects caught Δ | Pass Δ |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for c in contrasts:
        delta = _number(c["pass_delta"], "+d") if c["pass_delta"] is not None else f'[{c["worst"]:+d}, {c["best"]:+d}]'
        fields = (ARMS[c["arm"]], ARMS[c["baseline"]], str(c["valid"]), str(c["joint"]),
                  *(_number(c[k], "+,.1f") for k in ("lead_peak", "team_input", "team_output", "faults_detected")), delta)
        lines.append("| " + " | ".join(fields) + " |")
    lines += ["", "## All planned slots", "",
              "| Mission | Workflow | Peak / capacity | Lead input | Helper input | Cached | Team input | "
              "Output | Compactions | Elapsed | Private | Defects caught | Outcome |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in slots.values():
        fields = (MISSIONS[r["mission"]], ARMS[r["arm"]], _ratio(r, "lead_peak", "lead_capacity"),
                  *(_number(r.get(k)) for k in ("lead_input", "helper_input", "cached_input", "team_input",
                                                "team_output", "auto_compactions")),
                  _number(r.get("elapsed_s"), ",.0f", " s"), _ratio(r, "private_passes", "private_count"),
                  _ratio(r, "faults_detected", "faults_total"), r["status"])
        lines.append("| " + " | ".join(fields) + " |")
    lines += ["", "Private checks cover the final submission. The defect count measures how many seeded faults "
              "the submitted tests caught. Neither count represents independent missions. Outcomes are automated grades. "
              "Saved notes alone do not establish evidence quality. Infrastructure incidents and pending launches "
              "remain in starts but outside valid outcomes. Unstarted slots have no score.", ""]
    return "\n".join(lines)


def build(output, rows):
    """Write four new files beside the raw export. No evidence is overwritten."""
    output = Path(output)
    for name in ("arm_summary.csv", "paired.csv", "report.md", "index.html"):
        if (output / name).exists():
            raise FileExistsError(output / name)
    slots = _slots(list(rows))
    stats = [_summary(a, [r for r in slots.values() if r["arm"] == a]) for a in ARMS]
    pairs, contrasts = _contrasts(slots)
    payload = dict(missions=MISSIONS, arms=ARMS, slots=list(slots.values()), stats=stats, contrasts=contrasts)
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    html = Path(__file__).with_name("dashboard.html").read_text(encoding="utf8").replace("{{DATA}}", data)
    for name, records in (("arm_summary.csv", stats), ("paired.csv", pairs)):
        with (output / name).open("x", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    for name, contents in (("report.md", _report(slots, stats, contrasts)), ("index.html", html)):
        with (output / name).open("x", encoding="utf8") as stream:
            stream.write(contents)
